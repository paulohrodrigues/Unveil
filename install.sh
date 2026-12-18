#!/bin/sh
set -eu
install_unveil() {
    umask 077
    [ "$(uname -sm)" = "Linux x86_64" ] || { echo "Linux x86-64 required." >&2; exit 1; }
    [ "$(id -u)" != 0 ] || { echo "Run without sudo." >&2; exit 1; }
    case "${1-auto}" in auto|codex|claude|both) agent=${1-auto};; *) echo "Usage: sh install.sh [auto|codex|claude|both]" >&2; exit 1;; esac
    base="$HOME/.local/opt/unveil"
    bin="$HOME/.local/bin/unveil"
    if [ -e "$bin" ] || [ -L "$bin" ]; then
        [ "$(readlink "$bin")" = "$base/current/bin/unveil" ] || { echo "$bin already exists" >&2; exit 1; }
    fi
    export UV_NO_CONFIG=1
    unset VIRTUAL_ENV UV_PROJECT UV_WORKING_DIRECTORY PYTHONPATH PYTHONHOME
    mkdir -p "$base" "$HOME/.local/bin"
    temp=$(mktemp -d)
    trap 'rm -rf -- "$temp"' EXIT
    case "$0" in
        */install.sh|install.sh) src=$(cd "$(dirname "$0")" && pwd);;
        *) src="$temp/Unveil"
           git clone --quiet --depth=1 https://github.com/paulohrodrigues/Unveil.git "$src";;
    esac
    if ! command -v uv >/dev/null; then
        curl -qfsSL https://github.com/astral-sh/uv/releases/download/0.10.9/uv-x86_64-unknown-linux-gnu.tar.gz -o "$temp/uv.tar.gz"
        (cd "$temp"
        echo '20d79708222611fa540b5c9ed84f352bcd3937740e51aacc0f8b15b271c57594  uv.tar.gz' | sha256sum -c -
        tar -xzf uv.tar.gz uv-x86_64-unknown-linux-gnu/uv)
        PATH="$temp/uv-x86_64-unknown-linux-gnu:$PATH"
        export PATH
    fi
    release=$(mktemp -d "$base/build.XXXXXXXX")
    export UV_PROJECT_ENVIRONMENT="$release"
    uv sync --locked --no-editable --project "$src" --python 3.12
    "$release/bin/python" -I -c 'import unveil.film'
    "$release/bin/unveil" setup "$agent"
    "$release/bin/unveil" doctor
    ln -s "$release" "$release.link"
    mv -Tf "$release.link" "$base/current"
    ln -sfn "$base/current/bin/unveil" "$bin"
    echo "Unveil installed in $bin. Start a new agent session."
    case ":$PATH:" in *":$HOME/.local/bin:"*) :;; *) echo 'Add ~/.local/bin to PATH for terminal use.';; esac
}
install_unveil "$@"
