# Relieve · Mapocho elevation evidence
26 December 2026 · Costanera / Tobalaba · review before publication

Use CC-BY/GEDTM30.tif for the first regional terrain test and CC-BY/ANADEM.tif as a sensitivity check. For the noncommercial river experiment use Kimen-NC separately. Neither raster resolves underwater geometry. No data in this package are suitable for engineering, navigation, clearance or flood decisions.

## What can ship

* The two small GeoTIFFs carry the OpenTopography catalogue's CC BY 4.0 terms. Preserve credit, links and modifications in CC-BY/README.md. This permits redistribution, adaptation and commercial use.
* Kimen-NC contains an adaptation for noncommercial use with attribution. Keep its source notice with the data. The MOP terms are specific to its archive. Do not label this packet as a whole CC BY or apply a permissive code license to these data. For a future commercial version, exclude this component and its derived geometry unless separately authorized.
* Public GitHub, Pages, client-side tiles and downloads to a phone all expose material to others. Maintain separate source records and build outputs. Attribution in an about screen and a notice next to downloadable data should travel together.
* Do not merge restricted elevations into an OSM-derived database by default. Keep an independent source coordinate system and stationing, with runtime overlays where appropriate. Separate files alone cannot establish legal independence. Check any conflated export under the [OSMF collective database guidance](https://osmfoundation.org/wiki/Licence/Community_Guidelines/Collective_Database_Guideline_Guideline). No OSM geometry is included here.
* Chilean [Law 17.336, article 3(17)](https://www.bcn.cl/leychile/navegar?idNorma=28933) distinguishes factual data from protected original compilation choices and separately protected content. [Law 20.285, article 10](https://www.bcn.cl/leychile/navegar?idNorma=276363) supplies an access procedure. Obtaining a file alone does not establish permission to republish the entire work. These are practical licensing recommendations, not a legal opinion.

## Local test and limitations

The pilot covers E 349920–351420 and N 6300403–6301903 m in WGS84 / UTM 19S. Sampled the OpenRM 2026-12-25 scene's clipped river centerline every 5 m from 0 through 1335 m, using the cell containing each point. Ordinary least squares of height against distance gives these descriptive downstream trends.

| Surface | Fall in metres per kilometre |
| --- | ---: |
| Copernicus GLO-30 DSM | 12.00 |
| ANADEM | 11.56 |
| GEDTM30 | 12.70 |

The 268 samples oversample roughly 30 m cells. The products can share inputs. These slopes describe broad relief, not water gradient. Bridge tops, walls and nearby buildings contaminate local values. The Kimen profile has its own origin, with 291.9 m between the Los Leones and Padre Letelier markers. Our OSM crossing separation is about 304 m along the line. Do not apply a single station offset without checking residuals.

## Other leads and exclusions

1. [Providencia–SAF agreement](https://firma.providencia.cl/dsign/temp/0001526046.PDF), December 2019, PDF pages 5–7 and 9. October 2019 LiDAR, calibrated LAS, MDT and MDS GeoTIFFs, 1:1000 SHP/DWG, 0.5 m contours and spot heights. SIRGAS-Chile UTM 19S, EGM08 orthometric elevations. The specified 7 cm refers to imagery. Neither terrain pixel size nor vertical accuracy follows from it. Confirm actual delivery, coverage polygon, quality and permissions before use.
2. [Lo Saldes, INH 01-2014](https://inh.cl/wp/wp-content/uploads/2018/02/01-2014-Mapocho-Costanera-Metropolitana_Modelo_v2.pdf), 1,659 m study reach ending 50 m downstream of Los Leones. Private client Sociedad Concesionaria Costanera Norte S.A. The short brief is outside Kimen. Request full study and terms for the upstream gap. The [Vitacura report](https://www.inh.cl/arcgis/522_Mapocho_Vitacura_2017.pdf) concerns another reach.
3. [Santiago 2014 SPOT photogrammetry](https://doi.org/10.5069/G97M064K), Hussain (2021), CC BY 4.0. 10 m nominal, 451.81 MB LAZ in UTM 19S. Bounding box includes our pilot. Vertical reference is unknown in the LAZ metadata. Check point coverage, bias and building returns first. The [5 m Pléiades survey](https://doi.org/10.5069/G9CC0XWZ) is farther east. Its western bound of 70.57144° W misses the pilot.
4. [CIREN contours](https://www.ciren.cl/productos/curvas_de_nivel), 1 m interval advertised for the RM below 2,000 m. Verify coverage, cost, vintage and derived redistribution in writing. Interval does not establish accuracy.
5. [Copernicus GLO-30 licence](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf), articles 4–6. Public redistribution and modification allowed with the applicable original or modified credit, liability disclaimer, absence of implied endorsement and required downstream obligations. Consult the exact text before distribution. No direct Copernicus raster is bundled.
6. [FABDEM V1-2](https://research-information.bris.ac.uk/en/datasets/fabdem-v1-2/), building and forest bias correction. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) requires noncommercial use and share-alike for shared adaptations. Keep optional.
7. A stage or flow observation at a different river station cannot establish the water level at a bridge without a local reference, timestamp and hydraulic relationship. Keep water scenarios independent of the bed.

Read ../requests-es.md for unsent acquisition drafts.
