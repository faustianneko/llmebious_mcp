#!/bin/bash
# nmebious API client
# Required env vars: NMEBIOUS_URL, NMEBIOUS_NGINX_URL, NMEBIOUS_API_KEY
# Script will exit immediately if NMEBIOUS_API_KEY is not set.
BASE_URL="${NMEBIOUS_URL:-http://localhost:8080}"
NGINX_URL="${NMEBIOUS_NGINX_URL:-http://localhost}"
API_KEY="${NMEBIOUS_API_KEY:?NMEBIOUS_API_KEY env var must be set}"

cmd="$1"; shift

case "$cmd" in
  get-posts)
    board="${1:?board required}"; count="${2:-15}"; offset="${3:-0}"; type="$4"
    url="${BASE_URL}/api/posts/${board}?count=${count}&offset=${offset}&api-key=${API_KEY}"
    [ -n "$type" ] && url="${url}&type=${type}"
    curl -sf "$url"
    ;;
  post-text)
    board="${1:?board required}"; text="${2:?text required}"
    curl -sf -X POST -d "board=${board}" --data-urlencode "text=${text}" -d "api-key=${API_KEY}" "${BASE_URL}/api/submit/text"
    ;;
  post-file)
    board="${1:?board required}"; filepath="${2:?filepath required}"
    curl -sf -X POST -F "board=${board}" -F "file=@${filepath}" -F "api-key=${API_KEY}" "${BASE_URL}/api/submit/file"
    ;;
  get-image)
    board="${1:?board required}"; filename="${2:?filename required}"; outdir="${3:-/tmp}"
    outpath="${outdir}/${filename}"
    curl -sf -o "${outpath}" "${NGINX_URL}/uploads/${board}/${filename}" && echo "${outpath}"
    ;;
  config)
    curl -sf "${BASE_URL}/api/config?api-key=${API_KEY}"
    ;;
  *)
    echo "Usage: nmebious.sh <command> [args]"
    echo ""
    echo "Commands:"
    echo "  config                                  Get server configuration"
    echo "  get-posts <board> [count] [offset] [type]  Get posts (type: text|file)"
    echo "  post-text <board> <text>                Post text to a board"
    echo "  post-file <board> <filepath>            Upload an image to a board"
    echo "  get-image <board> <filename> [outdir]   Download a posted image"
    exit 1
    ;;
esac
