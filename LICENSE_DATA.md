# Data licence

Data, dictionaries, prompt templates, figure source data and numerical outputs in this package are licensed under Creative Commons Attribution 4.0 International (CC BY 4.0).

Licence: https://creativecommons.org/licenses/by/4.0/
Legal code: https://creativecommons.org/licenses/by/4.0/legalcode.en

Attribution: Zhao, Yifan; Xi, Guangliang; Chen, Cheng; Ye, Xinyue; Zhang, Min; Hou, Jingyi; Guo, Jie; Guo, Chuyi; Zhen, Feng. Selected landscapes in short-video representations of urban places: data and code.

This licence covers the research contributions distributed in this package. Third-party source videos retain their respective rights. Third-party geographic inputs are redistributed only as block-level derived indicators and derived metadata; the original upstream data are not included. Upstream terms and attribution requirements, where applicable, remain with the source providers:

- **Douyin video identifiers and links** (`data/videos.csv`, `figure_data/FigS1/FigS1_Nanning_sources_public.csv`): only public video identifiers/links and coded scene summaries are included; original videos, frames and screenshots are not redistributed and remain subject to the platform and rights holders.
- **National POI, December 2025; 2025 brand list and POI** (`data/geography/geography_indicators.csv`; derived columns in `X_204.csv` and `X_408.csv`): only 204-block derived indicators (density, diversity, shares) are included; raw POI or brand-list records are not redistributed. Users requiring the underlying records should obtain them from the original provider under its terms.
- **OpenStreetMap, 1 January 2025** (derived street-network indicators): © OpenStreetMap contributors, available under the Open Database License (ODbL); only derived block-level junction density and pedestrian-length share are included, not the original OSM extracts.
- **China Land Cover Dataset (CLCD), 2025** (derived land-cover shares): only derived block-level shares are included; the original raster data are not redistributed; consult the dataset's own citation and terms.
- **WorldPop, 2025** (derived population density for blocks with full buffer coverage): only the derived block-level log density is included; original population rasters are not redistributed; consult WorldPop's terms and citation guidance.
- **NASA Black Marble VNP46A4, 2025** (derived 1-km mean radiance): only derived block-level log nightlight values are included; original tiles are not redistributed; consult NASA Earthdata terms.
- **2022 building footprints (catalogue-documented)** (derived building coverage, density, size, shape, orientation and spacing indicators): only derived block-level metrics are included; original footprint geometries are not redistributed; consult the original footprint catalogue and provider terms.
- **Copernicus GLO-30 DSM, 2021** (derived relief, slope and elevation indicators): only derived block-level terrain metrics are included; original DSM tiles are not redistributed; Copernicus DEM attribution and terms apply to the source data.
- **China City Statistical Yearbook 2025 (2024 data)** and **China Statistical Yearbook 2026 (2025 data)** (derived city- and province-context indicators): only derived block-level contextual values are included; full yearbook tables are not redistributed; cite the respective yearbooks.
- **Verified news facts** (four unmodelled evidence-gate fields in `geography_indicators.csv`): only categorical evidence summaries are included; news text and source URLs are not redistributed.
- **Existing 204-block street-layout coding** (categorical `morphology`): derived authors' block coding is included in the geography tables.
- **Manual-review aggregates** (SI Table S1): only anonymous aggregate statistics are included; restricted review exports containing reviewer-level records, titles or local paths are not redistributed.

The CC BY 4.0 licence above does not override any upstream licence or rights in third-party source data. No DOI, release date or version is asserted here beyond the citation metadata in `CITATION.cff`.
