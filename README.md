# v.in.gsriver

GRASS GIS addon to download and import the [GSriver](https://doi.org/10.1038/s41597-025-06399-2)
global river vector dataset (Liu et al. 2025, *Scientific Data*).

See [v.in.gsriver.md](v.in.gsriver.md) for full usage documentation.

## Build

```sh
make MODULE_TOPDIR=$HOME/dev/grass
```

## Test

```sh
python3 -m pytest tests/
```
