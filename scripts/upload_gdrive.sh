#!/usr/bin/env bash
# Upload finished episode deliverables directly into Google Drive folder YT_SHORTS_READY.
# Usage: bash scripts/upload_gdrive.sh <mp4_path> <post_txt_path> [folder_id]
set -euo pipefail

MP4_PATH="${1:?Missing MP4 path}"
TXT_PATH="${2:?Missing POST_THIS.txt path}"
FOLDER_ID="${3:-1a95WhkprmqwmkeLHxjgrM1b13kM1VQSw}"

if [[ ! -f "$MP4_PATH" ]]; then
  echo "[UPLOAD] Error: MP4 file not found: $MP4_PATH" >&2
  exit 1
fi

if [[ ! -f "$TXT_PATH" ]]; then
  echo "[UPLOAD] Error: Text file not found: $TXT_PATH" >&2
  exit 1
fi

echo "[UPLOAD] Uploading $(basename "$MP4_PATH") to YT_SHORTS_READY ($FOLDER_ID)..."
gdrive mutate upload "$MP4_PATH" --parent "$FOLDER_ID" --mime-type "video/mp4"

echo "[UPLOAD] Uploading $(basename "$TXT_PATH") to YT_SHORTS_READY ($FOLDER_ID)..."
gdrive mutate upload "$TXT_PATH" --parent "$FOLDER_ID" --mime-type "text/plain"

echo "[UPLOAD] Verifying folder contents:"
gdrive readonly ls "$FOLDER_ID"
