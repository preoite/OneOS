#!/usr/bin/env python3
"""
Idempotent compatibility patcher for https://github.com/fahadalijaved/OneOS
Target: Samsung Galaxy A52 4G (a52q / SM-A525F) on UN1CA One UI 8.5 (SDK 36)
System: OxygenOS 16 (oxygen16-cph2745) only
"""

import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "OneOS").resolve()

def patch_file(rel_path: str, replacements: list[tuple[str, str, str]]) -> None:
    p = ROOT / rel_path
    if not p.is_file():
        raise FileNotFoundError(f"Missing expected upstream file: {p}")
    text = p.read_text(encoding="utf-8")
    changed = False
    for marker, old, new in replacements:
        if marker in text:
            continue
        if old not in text:
            raise RuntimeError(f"[{rel_path}] Upstream anchor not found for marker '{marker}'")
        text = text.replace(old, new, 1)
        changed = True
    if changed:
        p.write_text(text, encoding="utf-8")
        print(f"patched  {rel_path}")
    else:
        print(f"already  {rel_path}")

def main() -> None:
    if not (ROOT / "app-android/settings.gradle.kts").is_file():
        raise SystemExit(f"Not a OneOS repository: {ROOT}")

    # 1. Soc.kt: Snapdragon 720G (atoll -> SM7125)
    patch_file(
        "app-android/core/model/src/main/kotlin/com/fahadali/oneos/core/model/Soc.kt",
        [
            (
                '"atoll", "taro"',
                '"msmnile", "kona", "lahaina", "taro", "kalama", "pineapple", "sun", "canoe",',
                '"msmnile", "kona", "lahaina", "atoll", "taro", "kalama", "pineapple", "sun", "canoe",',
            ),
            (
                '"atoll" to "SM7125"',
                '        "taro" to "SM8450",',
                '        "atoll" to "SM7125",\n        "taro" to "SM8450",',
            ),
            (
                '"SM7125" to "Snapdragon 720G"',
                '        "SM8450" to "Snapdragon 8 Gen 1",',
                '        "SM7125" to "Snapdragon 720G",\n        "SM8450" to "Snapdragon 8 Gen 1",',
            ),
        ],
    )

    # 2. Profiles.kt: Register Galaxy A52 4G (a52q) with OxygenOS 16 ONLY
    patch_file(
        "app-android/core/model/src/main/kotlin/com/fahadali/oneos/core/model/Profiles.kt",
        [
            (
                'const val ID_A52Q = "a52q"',
                '    const val ID_A53 = "a53"',
                '    const val ID_A52Q = "a52q"\n    const val ID_A53 = "a53"',
            ),
            (
                'val A52Q = withPixelOs(',
                '    val A53 = withPixelOs(PhoneProfile(',
                '''    val A52Q = withPixelOs(PhoneProfile(
        id = ID_A52Q,
        label = "Galaxy A52 4G",
        modelPrefix = "SM-A525",
        codename = "a52q",
        socModel = "SM7125",
        form = FormFactor.BAR,
        choices = listOf(OXYGEN16_CHOICE),
        notes = listOf(olderVendor("30 (Android 11)", "4.14")),
    ))

    val A53 = withPixelOs(PhoneProfile(''',
            ),
            (
                'A33, A34, A52Q, A53,',
                'A06, A07_5G, A15, A24, A25, A33, A34, A53, E55,',
                'A06, A07_5G, A15, A24, A25, A33, A34, A52Q, A53, E55,',
            ),
        ],
    )

    # 3. ApkSeries.kt: Attach ID_A52Q to S25 series (includes oxygen16 in series.txt)
    patch_file(
        "app-android/core/model/src/main/kotlin/com/fahadali/oneos/core/model/ApkSeries.kt",
        [
            (
                'Profiles.ID_A34, Profiles.ID_A52Q,',
                'Profiles.ID_A33, Profiles.ID_A34,',
                'Profiles.ID_A33, Profiles.ID_A34, Profiles.ID_A52Q,',
            ),
        ],
    )

    # 4. CustomRom.kt: Allow UN1CA One UI port when vendor/bootloader prove real A525 hardware
    patch_file(
        "app-android/core/model/src/main/kotlin/com/fahadali/oneos/core/model/CustomRom.kt",
        [
            (
                'val unicaA52q =',
                '        if (port) {',
                '''        val unicaA52q = oneUi && (
            modelCode.startsWith("A525") ||
                s.model.trim().uppercase().startsWith("SM-A525") ||
                vendorCode.startsWith("A525") ||
                s.vendorModel.trim().uppercase().startsWith("SM-A525") ||
                bl.startsWith("A525")
            )
        if (port && !unicaA52q) {''',
            ),
        ],
    )

    # 5. FactProbe.kt: Prefer real a52q vendor properties when UN1CA spoofs ro.product.model
    patch_file(
        "app-android/core/device/src/main/kotlin/com/fahadali/oneos/core/device/FactProbe.kt",
        [
            (
                'val isUnicaA52q =',
                '        val model = props.get("ro.product.model").ifEmpty { Build.MODEL.orEmpty() }',
                '''        val vendorModel = props.get("ro.product.vendor.model")
        val vendorDevice = props.get("ro.product.vendor.device")
        val platProp = props.get("ro.board.platform")
        val blProp = Build.BOOTLOADER.orEmpty().takeIf { it.isNotEmpty() && it != Build.UNKNOWN }
            ?: props.first("ro.bootloader", "ro.boot.bootloader")
        val isUnicaA52q = vendorModel.uppercase().startsWith("SM-A525") ||
            vendorDevice.equals("a52q", ignoreCase = true) ||
            blProp.uppercase().startsWith("A525") ||
            platProp.equals("atoll", ignoreCase = true)
        val model = if (isUnicaA52q) {
            if (vendorModel.uppercase().startsWith("SM-A525")) vendorModel else "SM-A525F"
        } else props.get("ro.product.model").ifEmpty { Build.MODEL.orEmpty() }''',
            ),
            (
                'if (isUnicaA52q) {',
                '            device = props.first("ro.product.device", "ro.product.vendor.device").ifEmpty { Build.DEVICE.orEmpty() },',
                '            device = if (isUnicaA52q) { if (vendorDevice.equals("a52q", ignoreCase = true)) vendorDevice else "a52q" } else props.first("ro.product.device", "ro.product.vendor.device").ifEmpty { Build.DEVICE.orEmpty() },',
            ),
        ],
    )

    # 6. oneos_root.sh: Add a52q profile_info, oxygen16 pair, and launch hardware fallback
    patch_file(
        "app-android/app/src/full/assets/root/oneos_root.sh",
        [
            (
                'a52q) echo "SM-A525 a52q SM7125 bar" ;;',
                '        a53) echo "SM-A536 a53x s5e8825 bar" ;;',
                '        a52q) echo "SM-A525 a52q SM7125 bar" ;;\n        a53) echo "SM-A536 a53x s5e8825 bar" ;;',
            ),
            (
                '"a52q oxygenos16-cph2745") echo oxygen16 ;;',
                '        "a53 oxygenos16-cph2745") echo oxygen16 ;;',
                '        "a52q oxygenos16-cph2745") echo oxygen16 ;;\n        "a53 oxygenos16-cph2745") echo oxygen16 ;;',
            ),
            (
                'if [ "$M_PROFILE" = "a52q" ]; then',
                '''    model=$(getprop ro.product.model)
    case "$model" in "$1"*) ;; *) refuse "this phone ($model) is not a $1" ;; esac
    [ "$(getprop ro.product.device)" = "$2" ] || refuse "codename $(getprop ro.product.device), profile $M_PROFILE is $2"
    [ "$(getprop ro.soc.model)" = "$3" ] || refuse "chip $(getprop ro.soc.model), profile $M_PROFILE is $3"''',
                '''    model=$(getprop ro.product.model)
    dev=$(getprop ro.product.device)
    soc=$(getprop ro.soc.model)
    if [ "$M_PROFILE" = "a52q" ]; then
        vmodel=$(getprop ro.product.vendor.model)
        vdev=$(getprop ro.product.vendor.device)
        bl=$(getprop ro.bootloader)
        plat=$(getprop ro.board.platform)
        case "$model" in "$1"*) ;; *)
            case "$vmodel" in "$1"*) model="$vmodel" ;; *)
                case "$bl" in A525*) model="$1" ;; esac ;;
            esac ;;
        esac
        [ "$dev" = "$2" ] || [ "$vdev" != "$2" ] || dev="$vdev"
        [ -n "$soc" ] || [ "$plat" != "atoll" ] || soc="SM7125"
    fi
    case "$model" in "$1"*) ;; *) refuse "this phone ($model) is not a $1" ;; esac
    [ "$dev" = "$2" ] || refuse "codename $dev, profile $M_PROFILE is $2"
    [ "$soc" = "$3" ] || refuse "chip $soc, profile $M_PROFILE is $3"''',
            ),
        ],
    )

    # 7. switcher/assets/oneos_devices.tsv: Friendly entry for Galaxy A52 4G
    tsv = ROOT / "switcher/assets/oneos_devices.tsv"
    if tsv.is_file():
        tsv_text = tsv.read_text(encoding="utf-8")
        if "a525\t" not in tsv_text:
            sep = "" if tsv_text.endswith("\n") else "\n"
            tsv.write_text(tsv_text + sep + "a525\tGalaxy A52 4G\tdev_a536.webp\n", encoding="utf-8")
            print("patched  switcher/assets/oneos_devices.tsv")
        else:
            print("already  switcher/assets/oneos_devices.tsv")

    print("\nAll a52q + OxygenOS 16 patches applied cleanly.")

if __name__ == "__main__":
    main()
