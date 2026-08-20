#!/usr/bin/env python3
############################################################################
#
# MODULE:       v.in.gsriver
# AUTHOR(S):    Yann Chemin
# PURPOSE:      Download and import the GSriver global river vector dataset
# COPYRIGHT:    (C) 2026 by Yann Chemin
#
# SPDX-License-Identifier: Unlicense
#
#############################################################################

# %module
# % description: Downloads and imports the GSriver global river vector dataset.
# % keyword: vector
# % keyword: import
# % keyword: hydrology
# % keyword: rivers
# % keyword: network
# %end
# %option G_OPT_V_OUTPUT
# % description: Name for output vector map (a continent suffix is appended when several continents are imported)
# %end
# %option
# % key: continent
# % type: string
# % required: yes
# % multiple: yes
# % options: africa,asia_europe,north_america,oceania,russia,south_america
# % description: GSriver continent tile(s) to import
# % descriptions: africa;Africa;asia_europe;Asia and Europe (excluding Russia);north_america;North America;oceania;Oceania;russia;Russia;south_america;South America
# %end
# %option G_OPT_F_INPUT
# % key: input
# % required: no
# % description: Path to an already downloaded GSriver zip file (single continent only, skips download)
# %end
# %option G_OPT_M_DIR
# % key: download_dir
# % required: no
# % description: Directory to store downloaded and extracted files (default: a temporary directory, removed afterwards)
# %end
# %flag
# % key: r
# % description: Restrict import to the current computational region extent
# %end
# %flag
# % key: k
# % description: Keep downloaded and extracted files (do not delete download_dir)
# %end
# %flag
# % key: p
# % description: Patch multiple imported continents into a single output map
# %end

import atexit
import os
import shutil
import tempfile
import zipfile

import grass.script as gs

GSRIVER_ARTICLE_URL = "https://figshare.com/articles/dataset/GSriver/30119851"
GSRIVER_CITATION = (
    "Liu, Y., Wang, J., Liu, C. et al. An improved global river vector "
    "dataset based on multi-source river data fusion. Sci Data (2025). "
    "https://doi.org/10.1038/s41597-025-06399-2"
)

# continent key -> (zip file name, figshare download URL, MD5 checksum)
GSRIVER_TILES = {
    "africa": (
        "GSriver-AF-shp.zip",
        "https://ndownloader.figshare.com/files/57932599",
        "7da025352d5d02e0b11129e59c0e45a9",
    ),
    "asia_europe": (
        "GSriver-ASandEU-shp.zip",
        "https://ndownloader.figshare.com/files/57932608",
        "03b1e1f0b09f81edf4e90c6c6635cdfe",
    ),
    "north_america": (
        "GSriver-NA-shp.zip",
        "https://ndownloader.figshare.com/files/57932602",
        "a281b12e958270135ce8c8f98954acce",
    ),
    "oceania": (
        "GSriver-OA-shp.zip",
        "https://ndownloader.figshare.com/files/57932581",
        "792efb890c6803f35d48e05f8622cd53",
    ),
    "russia": (
        "GSriver-RUS-shp.zip",
        "https://ndownloader.figshare.com/files/57932593",
        "f664f49a098a0e3431afbf5a0bdc91e1",
    ),
    "south_america": (
        "GSriver-SA-shp.zip",
        "https://ndownloader.figshare.com/files/57932590",
        "dc3e4b98b855a6b4310f4ab730562c45",
    ),
}

cleanup_dirs = []


def cleanup():
    for path in cleanup_dirs:
        shutil.rmtree(path, ignore_errors=True)


def download_tile(continent, dest_dir):
    import hashlib
    import urllib.request

    name, url, md5sum = GSRIVER_TILES[continent]
    dest = os.path.join(dest_dir, name)
    gs.message(_("Downloading {name} for {continent}...").format(
        name=name, continent=continent))
    try:
        urllib.request.urlretrieve(url, dest)
    except OSError as error:
        gs.fatal(_("Unable to download {url}: {error}").format(
            url=url, error=error))

    digest = hashlib.md5()
    with open(dest, "rb") as zip_fd:
        for chunk in iter(lambda: zip_fd.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != md5sum:
        gs.fatal(_(
            "Checksum mismatch for {name}: the download is incomplete "
            "or corrupted, please retry"
        ).format(name=name))

    return dest


def extract_shapefile(zip_path, dest_dir):
    with zipfile.ZipFile(zip_path) as zip_fd:
        zip_fd.extractall(dest_dir)
    for root, _dirs, files in os.walk(dest_dir):
        for fname in files:
            if fname.lower().endswith(".shp"):
                return os.path.join(root, fname)
    gs.fatal(_("No shapefile (.shp) found in {path}").format(path=zip_path))
    return None


def import_tile(shapefile, out_name, restrict_to_region, overwrite):
    gs.message(_("Importing <{out}> from {shp}...").format(
        out=out_name, shp=shapefile))
    gs.run_command(
        "v.in.ogr",
        input=shapefile,
        output=out_name,
        flags="r" if restrict_to_region else "",
        overwrite=overwrite,
        quiet=True,
    )
    gs.vector_history(out_name)


def main(options, flags):
    output = options["output"]
    continents = options["continent"].split(",")
    local_input = options["input"]
    download_dir = options["download_dir"]
    restrict_to_region = flags["r"]
    keep_files = flags["k"]
    do_patch = flags["p"]
    overwrite = gs.overwrite()

    if local_input and len(continents) != 1:
        gs.fatal(_("The 'input' option requires exactly one 'continent' value"))

    work_dir = download_dir
    if not work_dir:
        work_dir = tempfile.mkdtemp(prefix="v_in_gsriver_")
        if not keep_files:
            cleanup_dirs.append(work_dir)
    else:
        os.makedirs(work_dir, exist_ok=True)

    imported_maps = []
    for continent in continents:
        if local_input:
            zip_path = local_input
        else:
            zip_path = download_tile(continent, work_dir)

        extract_dir = os.path.join(work_dir, continent)
        os.makedirs(extract_dir, exist_ok=True)
        shapefile = extract_shapefile(zip_path, extract_dir)

        map_name = output if len(continents) == 1 else "{}_{}".format(output, continent)
        import_tile(shapefile, map_name, restrict_to_region, overwrite)
        imported_maps.append(map_name)

    if do_patch and len(imported_maps) > 1:
        gs.message(_("Patching {n} continents into <{out}>...").format(
            n=len(imported_maps), out=output))
        gs.run_command(
            "v.patch",
            input=imported_maps,
            output=output,
            overwrite=overwrite,
            quiet=True,
        )
        gs.run_command("g.remove", type="vector", name=imported_maps,
                        flags="f", quiet=True)
        imported_maps = [output]

    gs.message(_("GSriver import complete: {maps}").format(
        maps=", ".join(imported_maps)))
    gs.message(_("When using this data, please cite:\n{cite}").format(
        cite=GSRIVER_CITATION))


if __name__ == "__main__":
    options, flags = gs.parser()
    atexit.register(cleanup)
    main(options, flags)
