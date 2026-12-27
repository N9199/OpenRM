# Attribution and extraction

Both files are cropped from the indicated OpenTopography releases under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the creators, retain source and license links and identify further changes. No endorsement is implied. Accessed 26 December 2026 in Santiago.

* GEDTM30.tif — Ho, Y.-F. and Hengl, T. (2025). Global ensemble digital terrain model 30m (GEDTM30), version 1.2, distributed by OpenTopography, https://doi.org/10.5069/G9BV7DT1. Method https://doi.org/10.7717/peerj.19673. WGS84 EPSG:4326, EGM2008 heights EPSG:3855.
* ANADEM.tif — Agência Nacional de Águas e Saneamento Básico (2025). ANADEM, A Digital Terrain Model for South America. Distributed by OpenTopography, https://doi.org/10.5069/G9736P4G. Method https://doi.org/10.3390/rs16132321. SIRGAS 2000 EPSG:4674, EGM2008 heights EPSG:3855. Corrects vegetation effects and can retain urban artifacts.

Only the bounding window was extracted. Elevations remain in metres on the native grids. The projected window includes a nominal 100 m margin. Use the file transforms and nodata masks. Do not align by pixel index. Use the following commands to reproduce from the source COGs.

```sh
gdal_translate -projwin_srs EPSG:32719 -projwin 349820 6302003 351520 6300303 /vsicurl/https://opentopography.s3.sdsc.edu/raster/ANADEM/ANADEM_be/anadem_v1_compressed_COG.tif ANADEM.tif
gdal_translate -projwin_srs EPSG:32719 -projwin 349820 6302003 351520 6300303 /vsicurl/https://opentopography.s3.sdsc.edu/raster/GEDTM30/GEDTM30_be/gedtm_rf_m_30m_s_20060101_20151231_go_epsg.4326.3855_v1.2.tif GEDTM30.tif
```
