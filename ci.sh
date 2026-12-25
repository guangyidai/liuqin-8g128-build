#!/usr/bin/env bash
# SPDX-License-Identifier: BSD-2-Clause-Patent
set -euo pipefail
TOP=$PWD
LOG="$RUNNER_TEMP/build-report.txt"
AGE="$RUNNER_TEMP/age/age"
retry() {
  local i
  for i in 1 2 3; do
    if "$@"; then return 0; fi
    sleep $((i * 5))
  done
  return 1
}
checkout_public() {
  local to=$1 name=$2 rev=$3
  git init -q "$to"
  git -C "$to" remote add origin "https://github.com/$name.git"
  retry git -C "$to" fetch -q --depth=1 --no-tags origin "$rev"
  git -C "$to" checkout --quiet --detach "$rev"
  test "$(git -C "$to" rev-parse HEAD)" = "$rev"
}
sources() {
  checkout_public device Dimerry/UniXNU-liuqin 9b6569992e1ef0d4eeb4f1e7d5c2e8fbe097d4d1
  checkout_public UniXNU UniXNU/UniXNU 733ec93c4b6e41e9b08eef71c7062a9f4758418f
  checkout_public uefi-sheng UniXNU/uefi-sheng f8cd5789f33614fabee0901fbb512b050efbaa58
  git -C device apply --check "$TOP/board.patch"
  git -C device apply "$TOP/board.patch"
  retry git -C device submodule update --init --depth 1 -- drivers/SoftwareAES
  for p in "$TOP"/device/patches/unixnu/*.patch; do git -C UniXNU apply "$p"; done
  retry git -C UniXNU submodule update --init --recursive --depth 1 --jobs 4
  retry git -C uefi-sheng submodule update --init --depth 1 --jobs 3 -- Common/Mu Common/Mu_OEM_Sample Mu_Basecore Silicium-ACPI Silicon/Silicium/OpensslPkg/Library/OpensslLib/openssl
  python3 device/scripts/prepare-uefi-overlay.py
  python3 UniXNU/scripts/porting-record.py check --device device
  (cd UniXNU; python3 unixnu defconfig liuqin_macos_defconfig -D ../device --os macos-27)
}
tools() {
  local dev llvm ld td bison
  dev=$(python3 - <<'PY'
import pathlib,re
lst=list(pathlib.Path('/Applications').glob('Xcode_26*.app'))
print(max(lst,key=lambda p:tuple(map(int,re.findall('[0-9]+',p.name)))) if lst else '/Applications/Xcode.app')
PY
)
  test -x "$dev/Contents/Developer/usr/bin/xcodebuild"
  export DEVELOPER_DIR="$dev/Contents/Developer"
  echo "DEVELOPER_DIR=$DEVELOPER_DIR" >> "$GITHUB_ENV"
  xcodebuild -version
  xcrun --sdk iphoneos --show-sdk-path
  xcrun --sdk driverkit --show-sdk-path
  retry brew install openssl@3 llvm lld mtools dtc nasm glslang shaderc spirv-tools blacktop/tap/ipsw unifdef zstd cmake ninja pkgconf bison
  if ! command -v rustup >/dev/null; then retry brew install rustup; export PATH="$(brew --prefix rustup)/bin:$PATH"; echo "$(brew --prefix rustup)/bin" >> "$GITHUB_PATH"; fi
  llvm=$(brew --prefix llvm)
  ld=$(brew --prefix lld)
  bison=$(brew --prefix bison)
  td="$TOP/uefi-toolchain"
  mkdir -p "$td"
  for n in clang llvm-lib llvm-rc llvm-nm llvm-objcopy; do ln -sf "$llvm/bin/$n" "$td/$n"; done
  ln -sf "$ld/bin/lld-link" "$td/lld-link"
  echo "CLANG_BIN=$td/" >> "$GITHUB_ENV"
  echo "$HOME/.cargo/bin" >> "$GITHUB_PATH"
  echo "$bison/bin" >> "$GITHUB_PATH"
  retry rustup toolchain install 1.98.0 --profile minimal --component rust-src
  rustup run 1.98.0 rustc --version
  df -h .
}
inputs() {
  (cd device; python3 scripts/build-liuqin-dtb.py; python3 scripts/check-liuqin.py)
  cd UniXNU
  python3 ../device/scripts/prepare-macos-install.py --page-size 16k
  test -s out/ipsw/26C5035r/kernelcache.decompressed
  df -h .
}
package() {
  export UNIXNU_KERNELCACHE="$UNIXNU_ROOT/out/ipsw/26C5035r/kernelcache.decompressed"
  cd device
  bash scripts/package.sh --os macos --page-size 16k --gpu-backend m2v --uefi "$UNIXNU_UEFI"
}
seal() {
  test -s "$WORK/boot/boot.img"
  test -s "$WORK/package.manifest.json"
  python3 verify_boot.py "$WORK/boot/boot.img" "$WORK/package.manifest.json"
  tar -C "$WORK" -cf - boot/boot.img boot/boot.json package.manifest.json payload/payload.json |
    "$AGE" -R recipient.txt -o "$RUNNER_TEMP/boot.age"
  mv "$RUNNER_TEMP/boot.age" sealed/boot.age
}
diagnose() {
  if [ ! -x "$AGE" ]; then return 0; fi
  touch "$LOG"
  python3 - "$LOG" "$WORK" <<'PY'
import pathlib,sys
log=pathlib.Path(sys.argv[1]);work=pathlib.Path(sys.argv[2])
with log.open('ab') as dest:
    for p in sorted((work/'logs').glob('**/*.log'))[-60:]:
        if p.is_file() and not p.is_symlink():
            dest.write(('\n== '+p.name+' ==\n').encode())
            with p.open('rb') as f:
                f.seek(max(0,p.stat().st_size-100000));dest.write(f.read())
PY
  tail -c 14000000 "$LOG" | gzip -c | "$AGE" -R recipient.txt -o "$RUNNER_TEMP/logs.age"
  mv "$RUNNER_TEMP/logs.age" sealed/logs.age
}
case "$1" in
  sources|tools|inputs|package|seal)
    echo "Starting $1"
    echo "==== $1 ====" >> "$LOG"
    "$1" >> "$LOG" 2>&1
    df -h .
    echo "Completed $1"
    ;;
  diagnose) diagnose ;;
  *) exit 2 ;;
esac
