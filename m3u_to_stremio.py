import os
import re
import json
import shutil

M3U_FILE = "playlist.m3u"
ADDON_ID = "com.emambo.yetutv.addon"
ADDON_NAME = "YetuTv Live"
CATALOG_ID = "yetutv_live"

def parse_m3u(filepath):
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Could not find {filepath}")

    channels = []
    current_info = None

    with open(filepath, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue

            if line.startswith("#EXTINF:"):
                name_match = re.search(r",(.*)$", line)
                logo_match = re.search(r'tvg-logo="([^"]*)"', line)
                group_match = re.search(r'group-title="([^"]*)"', line)
                id_match = re.search(r'tvg-id="([^"]*)"', line)

                raw_name = name_match.group(1).strip() if name_match else "Unknown Channel"
                raw_id = id_match.group(1).strip() if (id_match and id_match.group(1).strip()) else raw_name
                safe_id = "yetutv_" + re.sub(r"[^a-zA-Z0-9_-]", "_", raw_id).lower()

                current_info = {
                    "id": safe_id,
                    "name": raw_name,
                    "poster": logo_match.group(1).strip() if logo_match else "",
                    "group": group_match.group(1).strip() if group_match else "General"
                }

            elif not line.startswith("#") and current_info:
                current_info["url"] = line
                channels.append(current_info)
                current_info = None

    return channels

def build_stremio_files(channels):
    # Clean old generated folders to prevent stale files
    for folder in ["catalog", "stream"]:
        if os.path.exists(folder):
            shutil.rmtree(folder)

    os.makedirs("catalog/tv", exist_ok=True)
    os.makedirs("stream/tv", exist_ok=True)

    genres = sorted(list({ch["group"] for ch in channels if ch["group"]}))

    # 1. Write manifest.json
    manifest = {
        "id": ADDON_ID,
        "version": "1.0.0",
        "name": ADDON_NAME,
        "description": "Live TV channels for YetuTv",
        "resources": ["catalog", "stream"],
        "types": ["tv"],
        "idPrefixes": ["yetutv_"],
        "catalogs": [
            {
                "type": "tv",
                "id": CATALOG_ID,
                "name": "Live Channels",
                "extra": [{"name": "genre", "isRequired": False}],
                "genres": genres
            }
        ]
    }
    with open("manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    # 2. Write catalog/tv/yetutv_live.json and individual stream files
    metas = []
    for ch in channels:
        meta = {
            "id": ch["id"],
            "type": "tv",
            "name": ch["name"],
            "posterShape": "square",
            "genres": [ch["group"]]
        }
        if ch["poster"]:
            meta["poster"] = ch["poster"]
        metas.append(meta)

        stream_data = {
            "streams": [
                {
                    "title": f"{ch['name']} (Live)",
                    "url": ch["url"]
                }
            ]
        }
        stream_path = os.path.join("stream", "tv", f"{ch['id']}.json")
        with open(stream_path, "w", encoding="utf-8") as f:
            json.dump(stream_data, f, indent=2)

    catalog_path = os.path.join("catalog", "tv", f"{CATALOG_ID}.json")
    with open(catalog_path, "w", encoding="utf-8") as f:
        json.dump({"metas": metas}, f, indent=2)

    print(f"Generated manifest.json, catalog, and {len(channels)} stream files.")

if __name__ == "__main__":
    parsed_channels = parse_m3u(M3U_FILE)
    build_stremio_files(parsed_channels)
