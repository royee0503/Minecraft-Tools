"""材質包清單、版本對應與 ZIP 檢查。"""

from __future__ import annotations

import re
import unicodedata
import zipfile
import zlib
from pathlib import Path

import requests

from ..core.exceptions import VanillaTweaksError, VersionNotFoundError
from ..providers.vanillatweaks import get_pack_categories

# 備用版本：只有「讀不到網站版本清單」時，按 Enter 才會用到。
# 平常按 Enter 用的是網站上目前最新的版本，不需要手動更新這裡。
DEFAULT_VERSION = "26.3"


# 版本號格式：主版本.次版本，後面可以再加一段小版本。
# 例如 26.3、1.21、1.21.4、1.21.11、26.1.2
VERSION_PATTERN = re.compile(r"\d{1,2}\.\d{1,2}(\.\d{1,2})?")


PACKS_26_3 = [
    "UnbundledHayBales", "StickyPistonSides", "3DBookshelves",
    "HungerBarsGoldApple", "UnbundledDriedKelp", "SolidHoney", "SolidSlime",
    "DesaturatedResin", "LessPurplePurpur", "SofterWool",
    "AnimatedCampfireItem", "AshlessCampfires", "FencierFences",
    "GoldenSavanna", "HDEndFlash", "CircularSunandMoon", "SmootherOakLog",
    "SmootherStones", "SmoothDirt", "SmoothCoarseDirt", "BrighterNether",
    "ShorterGrass", "ShorterTallGrass", "QuieterRain", "QuieterThunder",
    "QuieterExplosions", "QuieterDispensersDroppers", "QuieterMinecarts",
    "QuieterFire", "QuieterNetherPortals", "QuieterWater", "QuieterPistons",
    "NoCaveSounds", "QuieterAllays", "QuieterArmadillos", "QuieterAxolotls",
    "QuieterBats", "QuieterBees", "QuieterCamels", "QuieterCats",
    "QuieterChickens", "QuieterCopperGolems", "QuieterCows",
    "QuieterDolphins", "QuieterEndermen", "QuieterFoxes", "QuieterFrogs",
    "QuieterHappyGhasts", "QuieterHorses", "QuieterIronGolems",
    "QuieterLlamas", "QuieterPandas", "QuieterParrots", "QuieterPigs",
    "QuieterRabbits", "QuieterSheep", "QuieterSniffers",
    "QuieterSnowGolems", "QuieterSquids", "QuieterStriders",
    "QuieterTadpoles", "QuieterTurtles", "QuieterVillagers",
    "QuieterWolves", "CleanGlass", "CleanStainedGlass", "CleanTintedGlass",
    "LowerFire", "NoFog", "CleanerWorldBorder", "WitherHearts",
    "PingColorIndicator", "SmootherFont", "SusSandGravel",
    "TechnobladePigs", "BlockOutlineRainbow", "JappaSpecIcons",
    "ConsistentUIFix", "ConsistentDecorPot", "PixelConsistentGhast",
    "PixelConsistentElderGuardian", "PixelConsistentWither",
    "PixelConsistentXPOrbs", "PixelConsistentBeaconBeam",
    "PixelConsistentSonicBoom", "PixelConsistentGuardianBeam",
    "BetterObservers", "BuddingAmethystBorders", "Fullbright",
    "FullAgeCropMarker", "DifferentStems", "HungerPreview",
    "MusicDiscRedstonePreview", "DirectionalHoppers",
    "DirectionalDispensersDroppers", "GroovyLevers", "CompassLodestone",
    "VisualCauldronStages", "VisualComposterStages", "ArabicNumerals",
    "3DChiseledBookshelves", "3DChains", "3DPointedDripstone", "3DMace",
    "3DLadders", "3DRails", "3DIronBars", "3DSugarcane", "3DLilyPads",
    "3DDoors", "3DMushrooms", "3DVines", "3DGlowLichen", "3DSculkVein",
    "3DStonecutters", "VisibleTripwires", "TripwireHookFix",
    "PixelConsistentSigns", "HangingSignLogs", "ColoredGlintRainbow",
    "AlternateEnchantGlint", "UnobtrusiveScaffolding",
    "AccurateScaffolding", "FullAgeAmethystMarker", "3DAmethyst",
]


PACKS_1_21_11 = [
    "HungerBarsGoldApple", "JappaSpecIcons", "ConsistentUIFix",
    "ConsistentDecorPot", "PixelConsistentGhast",
    "PixelConsistentElderGuardian", "PixelConsistentWither",
    "PixelConsistentXPOrbs", "PixelConsistentBeaconBeam",
    "PixelConsistentSonicBoom", "PixelConsistentGuardianBeam",
    "IronBarsFix", "ItemHoldFix", "CloudFogFix", "SusSandGravel",
    "TechnobladePigs", "ColoredHotbarSelOrange", "SmootherFont",
    "WitherHearts", "3DBookshelves", "3DChiseledBookshelves", "3DChains",
    "3DPointedDripstone", "3DMace", "3DLadders", "3DRails", "3DIronBars",
    "3DSugarcane", "3DLilyPads", "3DMushrooms", "3DVines", "3DGlowLichen",
    "3DStonecutters", "UnobtrusiveRain", "CleanGlass", "CleanStainedGlass",
    "CleanTintedGlass", "LowerFire", "NoFog", "CleanerWorldBorder",
    "BuddingAmethystBorders", "Fullbright", "HungerPreview",
    "MusicDiscRedstonePreview", "StickyPistonSides", "DirectionalHoppers",
    "DirectionalDispensersDroppers", "GroovyLevers", "CompassLodestone",
    "VisualCauldronStages", "VisualComposterStages", "ArabicNumerals",
    "QuieterAllays", "QuieterArmadillos", "QuieterAxolotls", "QuieterBats",
    "QuieterBees", "QuieterCamels", "QuieterCats", "QuieterChickens",
    "QuieterCopperGolems", "QuieterCows", "QuieterDolphins",
    "QuieterEndermen", "QuieterFish", "QuieterFoxes", "QuieterFrogs",
    "QuieterGoats", "QuieterHorses", "QuieterIronGolems", "QuieterPandas",
    "QuieterParrots", "QuieterPhantoms", "QuieterPigs", "QuieterPolarBears",
    "QuieterRabbits", "QuieterSheep", "QuieterSniffers",
    "QuieterSnowGolems", "QuieterSquids", "QuieterVillagers",
    "QuieterWolves", "QuieterRain", "QuieterThunder", "QuieterFire",
    "QuieterNetherPortals", "QuieterWater", "QuieterPistons",
    "NoCaveSounds", "VariatedMushroomBlocks", "CircularSunandMoon",
    "HDEndFlash", "SmootherOakLog", "BrighterNether", "ShorterGrass",
    "ShorterTallGrass", "UnbundledHayBales", "SolidHoney", "SolidSlime",
    "SofterWool", "AnimatedCampfireItem", "AshlessCampfires",
    "FencierFences", "VisibleTripwires", "TripwireHookFix",
    "UniversalLushGrass", "GoldenSavanna", "FullAgeCropMarker",
    "DifferentStems", "JappaObserver", "BetterObservers",
    "ColoredGlintRainbow", "AlternateEnchantGlint",
    "UnobtrusiveScaffolding", "AccurateScaffolding", "3DTiles", "3DDoors",
    "FullAgeAmethystMarker", "3DAmethyst", "SmootherWarpedPlanks",
    "PixelConsistentSigns", "HangingSignLogs",
]


# 清單選用規則：版本 >= 前面的數字，就用那一份（由新到舊，第一個符合的）。
PACK_SETS = [
    ((26, 0), "TaurusTweaks 26.3 版", PACKS_26_3),
    ((0, 0), "TaurusTweaks 1.21.11 版", PACKS_1_21_11),
]


def version_tuple(version: str) -> tuple[int, ...]:
    """把 "1.21" 轉成 (1, 21)，方便比較新舊。"""
    return tuple(int(part) for part in version.split(".") if part.isdigit())


def pick_pack_set(version: str) -> tuple[str, list[str]]:
    """
    依版本挑要下載的材質包清單，回傳 (清單名稱, 材質包名稱列表)。

    26.x 以後（含之後出現的新版本）用 26.3 的清單；
    1.21 及更舊的用 1.21.11 的清單。
    清單裡網站該版本沒有的包，之後會列為「尚未更新」，不算錯誤。
    """

    current = version_tuple(version)
    for minimum, label, packs in PACK_SETS:
        if current >= minimum:
            return label, packs
    return PACK_SETS[-1][1], PACK_SETS[-1][2]


def normalize_version(text: str) -> str:
    """
    整理使用者輸入的文字：
    - 全形轉半形（例如 ２６．３ -> 26.3）
    - 中文句號、逗號轉成點
    - 去掉前面的 v、mc、minecraft 等字
    - 去掉空白
    - 1.21.x、1.21.* 視為 1.21（代表任何小版本）
    """

    text = unicodedata.normalize("NFKC", text).strip().lower()
    text = text.replace("。", ".").replace(",", ".").replace("，", ".")
    text = re.sub(r"^(minecraft|mc|v)\s*", "", text)
    text = text.replace(" ", "")
    return re.sub(r"\.(x|\*)$", "", text)


def version_candidates(version: str) -> list[str]:
    """
    列出可能的版本，越精確越前面。

    Vanilla Tweaks 以「大版本」分類（網站上只有 1.21，沒有 1.21.4），
    所以要一層一層去掉最後的小版本號再找：
        1.21.11 -> ["1.21.11", "1.21"]
        26.3.1  -> ["26.3.1", "26.3"]
        26.3    -> ["26.3"]
    至少保留兩段（主版本.次版本），不會退到只剩 "1"。
    """

    parts = version.split(".")
    candidates = []
    while len(parts) >= 2:
        candidates.append(".".join(parts))
        parts.pop()
    return candidates


def resolve_version(
    session: requests.Session,
    requested: str,
    supported: list[str]
) -> tuple[str, dict[str, str]]:
    """
    把使用者輸入的版本，對應到網站實際有資料的版本。

    - 網站版本清單裡有的，優先嘗試（1.21.4 -> 直接用 1.21，不浪費請求）
    - 清單沒列到、或讀不到清單時，改成直接向網站確認（404 就退一層）
    這樣網站日後新增版本、或版本清單格式變了，都不會讓程式壞掉。

    回傳 (實際使用的版本, 材質包分類對照表)。
    """

    candidates = version_candidates(requested)
    known = [c for c in candidates if c in supported]
    others = [c for c in candidates if c not in supported]

    for candidate in known + others:
        try:
            return candidate, get_pack_categories(session, candidate)
        except VersionNotFoundError:
            continue

    if supported:
        hint = f"目前有的版本：{'、'.join(supported)}"
    else:
        hint = "（也讀不到網站的版本清單，可能是網站暫時擋下連線）"

    raise VersionNotFoundError(
        f"Vanilla Tweaks 找不到 {requested} 的材質包資料，請重新輸入。{hint}"
    )


PARTIAL_NAME = re.compile(r"\.VanillaTweaks_MC[0-9.]+\.zip\.[0-9a-f]{8}\.part")


def leftover_downloads(folder: Path) -> list[str]:
    """
    疑似中斷下載留下的暫存檔。沒有可證明歸屬的紀錄，只供回報，不清除。
    """
    if not folder.is_dir():
        return []
    return sorted(
        p.name for p in folder.iterdir() if PARTIAL_NAME.fullmatch(p.name) and p.is_file()
    )


def read_selected_packs(zip_path: Path) -> list[str]:
    """
    讀取 ZIP 內的 Selected Packs.txt，
    取得實際打包進去的材質包名稱。
    """

    try:
        with zipfile.ZipFile(zip_path) as archive:
            try:
                text = archive.read("Selected Packs.txt").decode("utf-8")
            except KeyError:
                return []
    except (zipfile.BadZipFile, zlib.error, ValueError, RuntimeError) as exc:
        raise VanillaTweaksError(
            f"ZIP 內容無法讀取，檔案保留在 {zip_path}：{exc}"
        ) from exc

    # 只取 "Combined packs:" 之前、以 Tab 開頭的行。
    main_part = text.split("Combined packs:")[0]
    return [
        line.strip()
        for line in main_part.splitlines()
        if line.startswith("\t")
    ]
