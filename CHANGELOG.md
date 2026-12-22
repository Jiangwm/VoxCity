# Changelog

## Unreleased

### Changed

- **GPU ground radiation matches the CPU on rooftops and water.** With the
  default `include_building_roofs=False`, `voxcity.simulator_gpu` ground
  direct/global/cumulative irradiance and sunlight-hour maps now return NaN on
  building roofs and water, exactly like the CPU maps. Pass
  `include_building_roofs=True` to evaluate roofs (unchanged). See ADR 0029.
- `get_voxcity` and `get_voxcity_CityGML` now emit a `UserWarning` for each
  keyword argument nothing reads (for example `save_voxcity=False` instead of
  `save_voxcity_data=False`), with a "did you mean" hint. The keyword is still
  ignored, so existing code keeps running (ADR 0034).
- The visibility entry points (`get_view_index`, `get_sky_view_factor_map`,
  `get_surface_view_factor`, `get_landmark_visibility_map`,
  `get_surface_landmark_visibility`, CPU and GPU) warn the same way when
  called directly with a keyword they do not read. This also surfaces CPU
  options the GPU versions ignore, such as `N_rays` or `sky_diffuse` (ADR 0035).
- The solar entry points (CPU ground/building/cumulative/EPW and GPU ground,
  building, volumetric, cumulative, sunlight-hours and EPW functions, 21 in
  total) warn the same way about keywords that nothing along their forwarding
  chain reads. Internal forwarding (global -> direct/diffuse, cumulative ->
  instantaneous) stays silent; the known-key sets are drift-tested against an
  AST harvest of the chain (ADR 0043).
- The ENVI-met entry points (`export_inx`, `create_xml_content`,
  `generate_edb_file`, `EnvimetExporter.export`) warn the same way about
  keywords they do not read (ADR 0044).
- The remaining exporters (`export_cityles`, `export_geotiffs`, and the
  CityLES / GeoTIFF / NetCDF / MagicaVoxel / OBJ adapters) warn the same way
  about keywords they do not read (ADR 0045).

### Fixed

- Surface landmark visibility (CPU) traced rays in swapped u/v coordinates, so
  faces facing the landmark were reported as not visible (ADR 0022).
- GPU ground landmark visibility no longer places observers inside the landmark
  building itself (ADR 0024).
- Building footprints in a projected CRS (e.g. EPSG:3857) no longer produce an
  all-zero building grid (ADR 0021).
- `grid_to_geodataframe` / `grid_to_point_geodataframe` return an empty
  GeoDataFrame for zero-size grids instead of raising ZeroDivisionError (ADR 0023).
- Direct irradiance is 0, never negative, when the sun is at or below the
  horizon (CPU ground and building, GPU ground) (ADR 0028).
- `envimet.save_file` creates missing parent directories as documented;
  `export_large_voxel_model` handles zero-size arrays (ADR 0025).
- Silent fallbacks and mesh-extraction failures are now logged as warnings
  (ADR 0020, 0027).
- EPW radiation values marked missing (9999) or negative are read as 0 W/m²
  with a warning instead of being fed to the solar simulators (ADR 0031).
- Grid builders raise `InvalidRectangleError` (a ValueError and TypeError) for
  fewer than 4 rectangle vertices instead of a NoneType TypeError (ADR 0030).
- Loading min-height lists from HDF5 no longer copies values from the next
  grid cell into a cell whose last tuple is shorter than the widest one
  (data corruption with mixed scalar/tuple cells) (ADR 0033).
- GPU `get_sky_view_factor_map` accepts `elevation_min_degrees` /
  `elevation_max_degrees` (previously a "multiple values" TypeError) and the CPU
  spelling `N_rays` (previously ignored), like the CPU version (ADR 0036).
- GPU `get_view_index`, `get_sky_view_factor_map` and `get_landmark_visibility_map`
  now honour `obj_export=True` (documented but previously a no-op), writing the
  same OBJ files as the CPU versions; GPU `get_landmark_visibility_map` accepts
  `show_plot` instead of raising a "multiple values" TypeError (ADR 0037).
- No more "got multiple values for keyword argument" crashes when passing
  `show_plot` to CPU `get_global_solar_irradiance_using_epw` (instantaneous),
  `mode` to GPU `get_sky_view_factor_map`, or `elevation_min/max_degrees` to the
  legacy `get_sky_view_factor_map_gpu`; a static test guards against new ones
  (ADR 0038).
- `obj_export=True` in the CPU and GPU simulators no longer crashes with
  "vmin and vmax cannot be the same value" on uniform maps or all-zero
  night-time irradiance maps; those cells get the lowest colour. `grid_to_obj`
  keeps raising by default and gains `allow_degenerate_range` (ADR 0039).
- CPU `get_view_index` honours `show_plot` (default `True`, as before) like the GPU
  version, instead of always plotting (ADR 0040).
- Negative `direct_normal_irradiance` / `diffuse_irradiance` passed to the CPU and
  GPU solar APIs are clamped to 0 W/m² with a warning (same policy as EPW files)
  instead of producing negative irradiance (ADR 0041).
- GPU: a Taichi runtime reset issued by one module (e.g. the visibility
  domain being rebuilt for a new grid shape inside the diffuse/SVF path) now
  invalidates the field caches of every GPU module. Previously the solar ray
  tracer kept fields from the destroyed runtime and the next direct/global
  call segfaulted the interpreter (ADR 0042).
- ENVI-met export now writes the documented `model_description` into the INX
  file. Previously it only read the misspelled `model_desctiption`, so the
  README example left the default placeholder in place. The misspelling is
  still accepted as an alias (ADR 0044).
- `MagicaVoxelExporter.export` and `OBJExporter.export` no longer swallow
  write failures and re-raise a misleading `TypeError`. The original
  exception is propagated (ADR 0046).
- `max_voxel_ram_mb` now raises `MemoryError` when the estimated voxel grid
  exceeds the limit, as documented. Previously the raise was swallowed and
  the grid was allocated anyway (ADR 0047).
- `get_voxcity_CityGML` no longer swallows CRS conversion failures. A failed
  `to_crs` used to leave `extras['building_gdf']` in the loader CRS
  (EPSG:6697), so lon/lat landmark queries missed projected footprints
  (ADR 0048).
- `get_voxcity_CityGML` now honours `voxel_dtype`, `max_voxel_ram_mb` and
  `print_class_info`, matching `get_voxcity`. Previously those known keywords
  were ignored, so a CityGML run could not enforce the voxel RAM limit or
  change the voxel dtype (ADR 0049).
- `get_voxcity_CityGML` now masks canopy under buildings by default and
  honours `target_voxel_shape`, matching `get_voxcity`. Previously both known
  keywords were ignored (ADR 0050).
- CityLES `under_tree_cityles_code` now raises `ValueError` when the value is
  not an integer code. Previously an invalid override was swallowed and the
  exporter silently fell back to the class-name mapping (ADR 0051).
- `get_voxcity` now writes `extras['selected_sources']` before the default
  HDF5 save. Previously the default file omitted those sources, so a reload
  lost `building_complement_height` (ADR 0052).
- `get_voxcity` and `get_voxcity_CityGML` now raise when `target_voxel_shape`
  cannot be applied. Previously the error was logged and the un-normalized
  city was returned (ADR 0053).
- `get_voxcity_CityGML` now writes `extras['selected_sources']` before the
  default HDF5 save, matching `get_voxcity`. Previously a CityGML reload
  lost `building_complement_height` (ADR 0054).
- `mapvis=True` again draws land cover, building height, canopy height and
  DEM on a basemap. The pipeline refactor kept the flag and dropped the
  plots, so the option had become a silent no-op (ADR 0055).
- `get_land_cover_classes` raises `ValueError` for an unknown source, and
  CityLES export no longer swallows that failure. Previously an unknown
  source made `export_landuse` write CityLES code 4 for every cell
  (ADR 0056).
- `get_voxcity_CityGML` now stores `building_source`, `canopy_height_source`
  and `dem_source` on `city.extras`, matching the raster pipeline. Previously
  NetCDF export wrote empty `building_source` and `dem_source` attributes
  for CityGML models (ADR 0057).
- `get_class_priority` raises `ValueError` for sources without a priority
  table. Previously it returned `None`, and GDF land-cover rasterization
  crashed with `AttributeError` (ADR 0058).
- `voxcity generate` no longer opens grid plots (`gridvis`/`mapvis` stay
  off). `-q` now also silences generator progress prints and the CLI
  success lines (ADR 0059).
- `get_voxcity` and `get_voxcity_CityGML` honour `quiet` and
  `print_class_info` through voxelization. Previously the pipeline dropped
  both flags, and CityGML ignored `quiet` for its own logs (ADR 0060).
- Unknown `building_source` / `building_complementary_source` values raise
  `ValueError`. Previously the raster path crashed with `UnboundLocalError`,
  and CityGML silently skipped the complementary buildings. Supplying
  `building_gdf` together with an OSM/Overture complement no longer fails
  on an unassigned `floor_height` (ADR 0061).
- Unknown `canopy_height_source` / `dem_source` values raise `ValueError`.
  Previously an unavailable Earth Engine turned a misspelled name into
  Static canopy zeros or a flat DEM. `SourceDemStrategy` still falls back
  to a flat DEM when a known source fails to download (ADR 0062).
- `get_voxcity` and `get_voxcity_CityGML` pass `quiet` through to the
  default HDF5 save. Previously `quiet=True` still printed
  `VoxCity results saved to ...` (ADR 0063).
- Country lookup now calls `reverse_geocoder.search` with `verbose=False`.
  Previously the first lookup printed `Loading formatted geocoded file...`,
  including during `get_voxcity(..., quiet=True)` (ADR 0064).
- `get_canopy_height_grid` and `get_voxcity_CityGML` now download
  OpenStreetMap trees when `canopy_height_source="OpenStreetMap"`.
  Previously that name fell through to Earth Engine and, offline, became
  an all-zero canopy (ADR 0065).
- `get_voxcity_CityGML` now stores the downloaded OpenStreetMap tree
  table on `city.extras['tree_gdf']`, matching the raster pipeline.
  Previously the tree editor opened an empty table for those models
  (ADR 0066).
- `get_voxcity` and `get_voxcity_CityGML` now store a GeoDataFrame
  canopy's tree table on `city.extras['tree_gdf']`. Previously the
  canopy grid was built from those trees, but the tree editor opened
  an empty table (ADR 0067).
- Unknown `land_cover_source` values raise `ValueError` before any
  download. Previously an unavailable Earth Engine turned a misspelled
  name into an OpenStreetMap land-cover grid (ADR 0068).
- Complementary Open Building / DSM-DTM raster `ValueError`s now
  propagate. Previously a failed complementary rasterize was swallowed
  and the model kept only the base building heights (ADR 0069).
- `quiet=True` now silences OpenStreetMap land-cover and tree
  downloader progress prints. Previously `get_land_cover_grid` and
  `get_canopy_height_grid` still printed Overpass fetch, GeoJSON
  conversion, and downloaded-tree counts (ADR 0070).
- `get_voxcity_CityGML(..., quiet=True)` now silences CityGML loader
  progress prints and the file progress bar. Previously the loader
  still printed how many CityGML files it found (ADR 0071).
- An empty OpenStreetMap land-cover download now returns a GeoDataFrame
  with a `class` column. Previously rasterization crashed with
  `KeyError: 'class'` (ADR 0072).
- `quiet=True` now silences Microsoft Building Footprints and
  OpenEarthMapJapan download progress prints. Previously those
  generators still printed `Downloading geojson files` and
  `Downloading tiles` (ADR 0073).
- An empty Microsoft Building Footprints download now returns a
  GeoDataFrame with a `height` column. Previously building
  rasterization crashed with `KeyError: 'height'` (ADR 0074).
- An empty OpenStreetMap building download now returns a GeoDataFrame
  with a geometry column. Previously building rasterization crashed
  because the empty frame had no active geometry (ADR 0075).
- `quiet=True` now silences Overture building-join diagnostic prints.
  Previously `get_building_height_grid(..., "Overture", quiet=True)`
  still printed column names and the combined row count (ADR 0076).
- EUBUCCO and GBA building loads that return `None` for an uncovered
  rectangle now produce an empty building grid. Previously
  `get_building_height_grid` crashed with `AttributeError` (ADR 0077).
- `get_voxcity_CityGML` stores CityGML vegetation on
  `city.extras['tree_gdf']` in the tree-editor schema. Previously the
  canopy grid used those objects, but the tree editor opened an empty
  table (ADR 0078).
- `get_voxcity_CityGML` complementary building downloads now write to
  the requested `output_dir`. Previously `output_dir` was popped before
  those downloads, so they always used the default `output` directory
  (ADR 0079).
- Importing the EUBUCCO downloader no longer calls `logging.basicConfig`.
  `quiet=True` also silences the uncovered-area EUBUCCO error. Previously
  importing the generator reconfigured the root logger, and
  `get_building_height_grid(..., "EUBUCCO v0.1", quiet=True)` still logged
  that the target area had no EUBUCCO data (ADR 0080).
- `quiet=True` now silences Dynamic World and ESRI land-cover export
  progress prints. Previously `get_land_cover_grid(..., quiet=True)`
  still printed the selected image date and the saved GeoTIFF path
  (ADR 0081).
- `quiet=True` now silences GSI DEM product-choice progress logs.
  Previously `get_dem_grid(..., "GSI DEM Japan", quiet=True)` still
  logged which GSI resolution was written (ADR 0082).
- `quiet=True` now silences the building rasterizer's missing-height
  count. Previously `get_building_height_grid(..., quiet=True)` still
  logged how many footprints had no height (ADR 0083).
- `quiet=True` now silences ocean-detection progress logs. Previously
  `get_land_cover_grid(..., "OpenStreetMap", quiet=True)` still logged
  how many cells were classified as water (ADR 0084).
- `quiet=True` now silences the GeoPackage opening log. Previously
  `get_building_height_grid(..., "Local file", quiet=True)` still logged
  `Opening GPKG file` (ADR 0085).
- `quiet=True` now silences complementary building-height assignment logs.
  Previously `get_building_height_grid(..., quiet=True)` still logged how
  many missing heights were filled from the complementary source (ADR 0086).
- `quiet=True` now silences the GSI 3D Basic Map building-count log.
  Previously `get_building_height_grid(..., "GSI 3D Basic Map", quiet=True)`
  still logged how many buildings were loaded (ADR 0087).
- `quiet=True` now silences file-download success and retry logs.
  Previously `get_building_height_grid(..., "Microsoft Building Footprints",
  quiet=True)` still logged `File downloaded successfully` (ADR 0088).
- `quiet=True` now silences download-cache progress logs. Previously a
  second `get_building_height_grid(..., "OpenStreetMap", quiet=True)` still
  logged `Using cached` (ADR 0089).
- `quiet=True` now silences Overpass retry and failed-attempt logs.
  Previously `get_building_height_grid(..., "OpenStreetMap", quiet=True)`
  still logged `Overpass attempt failed` after an HTTP 500 (ADR 0090).
- `quiet=True` now silences AWS Open Data no-tile progress logs.
  Previously `get_land_cover_grid(..., "ESA WorldCover", quiet=True)`
  still logged `no tiles cover this area` (ADR 0091).
- Building footprints without a `height` column now rasterize as missing
  height. Previously a Local file GeoPackage or `building_gdf` with only
  geometry raised `KeyError: 'height'` (ADR 0092).
- An empty tree GeoDataFrame now produces zero canopy grids of the model
  shape. Previously sequential `get_voxcity` failed the voxel shape check,
  and parallel generation replaced the empty canopy with Static tree
  heights from land cover (ADR 0093).
- `quiet=True` now silences the auto-select country-detection log.
  Previously `get_voxcity(..., quiet=True)` still logged
  `Detected country for ROI center` when a data source was omitted
  (ADR 0094).
- `quiet=True` now silences the parallel canopy-repair progress log.
  Previously a quiet parallel generation still logged
  `Repairing canopy grid from land cover after parallel downloads`
  (ADR 0095).
- `update_voxcity(..., tree_gdf=empty, tree_gdf_mode="replace")` now
  clears the canopy. Previously the empty table was stored on extras
  while the previous canopy heights stayed in place (ADR 0096).
- Missing terrain now produces a flat DEM of the model shape. Previously
  CityGML with no relief crashed on `terrain_gdf=None`, and an empty
  terrain table interpolated to all-NaN elevations that failed
  voxelization (ADR 0097).
- CityGML tiles with no buildings now produce an empty building grid.
  Previously `get_voxcity_CityGML` crashed with `AttributeError` when the
  loader returned `building_gdf=None` (ADR 0098).
- GeoPackage loads now keep an existing `id` column. Previously
  `building_source="Local file"` replaced those ids with row numbers, so
  landmark lookup disagreed with the same footprints passed as a
  GeoDataFrame (ADR 0099).
- Landmark lookup now selects `MultiPolygon` building footprints. Previously
  point and drawn-polygon queries skipped those buildings even though
  rasterization wrote them into the id grid (ADR 0100).
- Complementary GeoTIFF heights now fill `MultiPolygon` footprints that have
  no height. Previously those buildings stayed at height 0 even when the
  raster covered them (ADR 0101).
- The building editor's area removal now deletes `MultiPolygon` footprints.
  Previously those buildings were drawn on the map but skipped by the
  removal polygon (ADR 0102).
- `display_buildings_and_draw_polygon` now draws `MultiPolygon` building
  footprints. Previously those buildings were omitted from the map even
  though a plain `Polygon` in the same table was drawn (ADR 0103).
- `create_land_cover_grid_from_gdf_polygon` now raises `ValueError` when the
  input table has no `class` column. Previously it failed with
  `KeyError: 'class'` (ADR 0104).
- `create_building_height_grid_from_gdf_polygon` now raises `ValueError` when
  the building table has no geometry column. Previously it failed with a
  GeoPandas `AttributeError` (ADR 0105).
- `create_land_cover_grid_from_gdf_polygon` now raises `ValueError` when the
  input table has no geometry column. Previously a table with `class` but no
  geometry failed with `AttributeError` (ADR 0106).
- Vegetation and DEM GeoDataFrame rasterization now raise `ValueError` when
  the input table has no geometry column. Previously those calls failed with
  a GeoPandas `AttributeError` (ADR 0107).
- `update_voxcity` now raises `ValueError` when a building or tree table has
  no geometry column. Previously those updates failed with a GeoPandas
  `AttributeError` (ADR 0108).
- `get_voxcity_CityGML` now raises `ValueError` when a building, terrain or
  vegetation table has no geometry column. Previously those runs failed with
  a GeoPandas `AttributeError` (ADR 0109).
- Landmark lookup now raises `ValueError` when the building table has no
  geometry column. Previously those queries failed with a GeoPandas
  `AttributeError` (ADR 0110).
- `display_buildings_and_draw_polygon` and `edit_building` now raise
  `ValueError` when the building table has no geometry column. Previously
  those calls failed with a GeoPandas `AttributeError` (ADR 0111).
- `create_tree_editor` now opens the tree editor. Previously every call
  raised `TypeError` because it passed the tree table as the VoxCity
  argument (ADR 0112).
- `edit_tree` now raises `ValueError` when a tree or building table has no
  geometry column. Previously those calls failed with a GeoPandas
  `AttributeError` (ADR 0113).
- `edit_landcover` and `build_building_geojson` now raise `ValueError` when
  a building table has no geometry column. Previously those calls failed
  with `AttributeError` (ADR 0114).
- Complementary building-height extraction now raises `ValueError` when a
  building table has no geometry column. Previously those calls failed with
  a GeoPandas `AttributeError` (ADR 0115).
- `process_building_footprints_by_overlap` now raises `ValueError` when a
  building table has no geometry column. Previously that call failed with a
  GeoPandas `AttributeError` (ADR 0116).
- `visualize_numerical_gdf_on_basemap` and `visualize_point_gdf_on_basemap`
  now raise `ValueError` when a table has no geometry column. Previously
  those calls failed with a GeoPandas `AttributeError` (ADR 0117).
- `filter_and_convert_gdf_to_geojson` now raises `ValueError` when a
  building table has no geometry column. Previously that call failed with a
  GeoPandas `AttributeError` (ADR 0118).
- `vectorized_edge_values` and `get_network_values` now raise `ValueError`
  when a polygon table has no geometry column. Previously those calls failed
  with a GeoPandas `AttributeError` (ADR 0119).
- Landmark lookup now returns row positions when a building table has no
  `id` column. Previously those queries returned `None` even though
  rasterization wrote row positions into the building id grid (ADR 0120).
- `filter_and_convert_gdf_to_geojson` now raises `ValueError` when a
  building table has no `height` column. Previously that call failed with
  `KeyError: 'height'` (ADR 0121).
- `fetch_elevations_for_points` now raises `ValueError` when a point or DEM
  table has no geometry column. Previously those calls failed with a
  GeoPandas `AttributeError` or `KeyError` (ADR 0122).
- `vectorized_edge_values` and `get_network_values` now raise `ValueError`
  when a polygon table has no value column. Previously those calls failed
  with `KeyError` (ADR 0123).
- `fetch_elevations_for_points` now raises `ValueError` when a DEM table
  has no elevation column. Previously that call failed with `KeyError`
  (ADR 0124).
- `visualize_numerical_gdf_on_basemap` and `visualize_point_gdf_on_basemap`
  now raise `ValueError` when a table has no value column. Previously
  those calls failed with `KeyError` (ADR 0125).
- `merge_gdfs_with_id_conflict_resolution` now raises `ValueError` when a
  table has no geometry column. Previously merging two tables without
  geometry returned a plain `DataFrame` (ADR 0126).
- `gdf_to_geojson_dicts` now raises `ValueError` when a table has no
  geometry column. Previously those calls returned features with
  `geometry=None` (ADR 0127).
- `create_land_cover_polygons` now raises `ValueError` when a land-cover
  GeoJSON feature has no geometry or `class`. Previously those calls
  failed with `KeyError` or `TypeError` (ADR 0128).
- `filter_buildings` now raises `ValueError` when a building GeoJSON
  feature has no geometry. Previously those calls failed with `KeyError`
  or `TypeError` (ADR 0129).
- `geojson_to_gdf` now raises `ValueError` when the input is `None` or a
  feature is not a mapping. Previously those calls failed with
  `TypeError` or `AttributeError` (ADR 0130).
- `get_buildings_in_drawn_polygon` now raises `ValueError` when a drawn
  polygon has no `vertices`. Previously those calls failed with
  `KeyError` or `TypeError` (ADR 0131).
- `find_building_containing_point` now raises `ValueError` when the
  target point is missing or incomplete. Previously those calls failed
  with `TypeError` or `IndexError` (ADR 0132).
- `load_gdf_from_multiple_gz` now raises `ValueError` when the path
  list is `None` or a path is `None`. Previously those calls failed
  with `TypeError` (ADR 0133).
- `filter_buildings` now raises `ValueError` when the plotting box is
  missing. Previously those calls failed with `AttributeError` (ADR 0134).
- `get_polygon_vertices` now raises `ValueError` when a drawn polygon
  has no `vertices`, or when an id lookup has no `id`. Previously those
  calls failed with `KeyError` or `TypeError` (ADR 0135).
- `merge_gdfs_with_id_conflict_resolution` now raises `ValueError` when
  `id_columns` is `None`. Previously that call failed with `TypeError`
  (ADR 0136).
- `extract_building_heights_from_geotiff` now raises `ValueError` when
  the GeoTIFF path is `None`. Previously that call failed with
  `TypeError` (ADR 0137).
- `get_gdf_from_gpkg` now raises `ValueError` when the GeoPackage path
  is `None`. Previously that call failed with `DataSourceError`
  (ADR 0138).
- `filter_and_convert_gdf_to_geojson` now raises `ValueError` when the
  rectangle vertices are missing, empty, or incomplete. Previously a
  missing rectangle returned an empty list (ADR 0139).

### Performance

- Saving and loading VoxCity HDF5 files serializes the per-cell building
  min-height lists about 2.5x (save) and 1.7x (load) faster; output is
  identical (ADR 0032).

## 1.9.0 (2026-10-31)

### Added

- **Command line.** `pip install voxcity` now installs a `voxcity` command.
  `voxcity generate --bbox W S E N --mesh 5 --export obj,envimet` builds a
  model and exports it; `voxcity export MODEL.h5 --to palm,geotiff` exports a
  saved one; `voxcity examples list|fetch` downloads a ready-made city; and
  `voxcity info MODEL.h5` prints its size, sources and extent. Formats: obj,
  envimet, palm, vox, netcdf, geotiff.
- **Ready-made example cities.** `voxcity.examples.load_example_city("tokyo")`
  downloads a prebuilt 1 km × 1 km, 5 m model from the
  `kunifujiwara/voxcity-example-cities` dataset on Hugging Face, checks its
  SHA-256 checksum and caches it. Sixteen city centres are listed by
  `list_example_cities()`; `example_city_path()` returns the cached HDF5 path.
  The models use only account-free sources and are released under ODbL 1.0;
  those outside Japan and the US use FABDEM terrain and are for non-commercial
  use only (CC BY-NC-SA 4.0). `scripts/build_example_cities.py` rebuilds them (issue #2).
- **No-account quickstart and tutorials.** `docs/examples/demo_quickstart.ipynb`
  builds a city, runs the solar and view simulations and exports it with
  nothing to sign up for; the README "Try in Colab" button opens it. New
  *Shade the Walk* tutorial (`demo_shade_the_walk.ipynb`): a year of sunlight
  along a walking route, then trees placed to shade it. The other tutorial
  notebooks were rebuilt in the same style.

### Changed

- The README, the docs home page and the PyPI description present the
  no-account path first; Earth Engine is documented as optional, for more
  sources. PyPI keywords, classifiers and project URLs updated.

## 1.8.3 (2026-10-25)

### Fixed

- **Static basemap plots showed "API KEY REQUIRED" tiles.** CARTO basemap
  tiles now require an API key. `plot_grid`, the `visualize_*_on_map` and
  `visualize_*_on_basemap` functions, and the street-network plots in
  `voxcity.geoprocessor.network` now default to `basemap='Esri light gray'`
  (no key needed). Other choices: `'Esri dark gray'`, `'Esri street'`,
  `'Esri topo'`, `'Esri satellite'`, or any contextily provider / XYZ URL.
  The old `'CartoDB ...'` names still work: they map to the closest Esri
  style and emit a `FutureWarning`. Zoom is capped at the provider's real
  tiles, so small areas no longer fetch "Map data not yet available" tiles.
- **Remaining interactive maps showed 403 "Access blocked" tiles on Google
  Colab.** `draw_rectangle_map`, `center_location_map_cityname`,
  `rectangle_map`, `display_buildings_and_draw_polygon` and the GPU solar
  mask drawer fell back to ipyleaflet's default OpenStreetMap basemap; they
  now use Esri World Street Map.

### Added

- `voxcity.utils.basemaps`: shared basemap definitions and the helpers
  `resolve_static_basemap`, `clamp_zoom` and `add_static_basemap`.

## 1.8.2 (2026-10-24)

### Fixed

- **`import voxcity` failed on Google Colab after `pip install voxcity`** with
  `AttributeError: 'numpy.ufunc' object has no attribute '__module__'`.
  timezonefinder 9.1.0 (2026-10-20) requires `numpy>=2.2`, so installing
  VoxCity upgraded numpy underneath Colab's already-loaded numpy 2.1.3.
  timezonefinder is now capped at `<9.1`; every other dependency accepts
  Colab's numpy, so the install no longer replaces it. If you already hit
  this, restart the session once (Runtime -> Restart session) and re-import.
- **Interactive map basemap showed 403 "Access blocked" tiles on Google Colab.**
  openstreetmap.org blocks Colab under its tile usage policy, so the
  OpenStreetMap basemap introduced in 1.8.1 did not render there.
  `create_rectangle_map` now uses Esri World Street Map (no key needed, tiles
  to zoom 19), and the "OpenStreetMap" option in the building, tree and
  land-cover editors is replaced by "Esri Street Map".

## 1.8.1 (2026-10-24)

### Fixed

- **Interactive map basemaps showed "API KEY REQUIRED" tiles.** CARTO now
  requires an API key for its raster basemap tiles, so `create_rectangle_map`
  rendered placeholder tiles instead of a map. The rectangle tool now uses
  OpenStreetMap, and the "CartoDB Positron" option in the building, tree and
  land-cover editors is replaced by "Esri Light Gray" (no key needed; native
  tiles to zoom 16, upscaled beyond).

## 1.8.0 (2026-10-23)

### Added

- **Canopy height from AWS Open Data, no account required.** New source
  `'High Resolution 1m Global Canopy Height Maps v2'` reads Meta/WRI CHMv2
  Cloud-Optimized GeoTIFFs from the public `dataforgood-fb-data` bucket over
  anonymous HTTPS, fetching only the window covering the area (no 185 MB tile
  downloads, no Earth Engine, no AWS credentials; works in Google Colab).
  When Earth Engine is unavailable, `get_voxcity` now auto-selects this
  source instead of `'Static'`/`'OpenStreetMap'`; it still falls back to
  `'Static'` if the area has no tiles or the bucket cannot be reached.
  Previously, when Earth Engine was unavailable, canopy came from
  OpenStreetMap trees (or 'Static' in Japan), so the no-Earth-Engine
  behavior changes.
  `voxcity.downloader.aws_opendata.fetch_cog_crop` is the reusable core for
  adding further AWS-hosted rasters. Optional kwargs `canopy_resample_res`
  and `canopy_resampling` ('nearest' | 'average' | 'max') control
  aggregation for coarse meshes. `canopy_resample_res` is in ground metres
  (converted to Web Mercator units at the area's centre latitude).
  The no-Earth-Engine fallback when CHMv2 has no tiles is the land-cover-based
  `'Static'` source, not OpenStreetMap trees; pass
  `canopy_height_source='OpenStreetMap'` explicitly to get OSM point trees
  without Earth Engine. If only some tiles are reachable, the unreachable
  ones are logged and treated as no canopy.
- **Terrain and land cover without Earth Engine or any account.**
  `'COPERNICUS'` (Copernicus GLO-30 on AWS), `'ESA WorldCover'` (2021 v200 on
  AWS) and `'FABDEM'` (University of Bristol archives) are now read directly,
  with only the window around the area transferred. New source
  `'USGS 3DEP 10m'` reads the US 1/3 arc-second bare-earth DEM from AWS.
  When Earth Engine is unavailable, the auto-selected DEM is now
  `'USGS 3DEP 10m'` in the US and `'FABDEM'` elsewhere (Japan keeps
  `'GSI DEM Japan'`) instead of `'Flat'`. If a DEM cannot be read the other
  login-free DEMs are tried first (`'USGS 3DEP 10m'` -> `'FABDEM'` ->
  `'COPERNICUS'`; `'FABDEM'` -> `'COPERNICUS'`; `'COPERNICUS'` -> `'FABDEM'`),
  then the grid falls back to flat; if WorldCover cannot be read land cover falls back to
  OpenStreetMap.

### Changed

- **CHMv2 is the default canopy everywhere**, with or without Earth Engine.
  `auto_select_data_sources` now picks `'High Resolution 1m Global Canopy
  Height Maps v2'` instead of v1, so the same area gives the same trees for
  every user. On independent lidar CHMv2 is more accurate than v1 (MAE
  4.3 -> 3.0 m, R² 0.53 -> 0.86, bias +2.6 -> 0.0 m; Meta/WRI CHMv2 paper).
  Results change for Earth Engine users who relied on the v1 default; pass
  `canopy_height_source='High Resolution 1m Global Canopy Height Maps'` to
  keep v1.
- **Canopy is masked under buildings by default** (all canopy sources).
  Cells that hold a building get zero canopy, so trees a model misreads on
  roofs no longer float above low buildings. Measured against Dutch AHN lidar
  in Amsterdam, CHMv2 marked 15-18% of roof interiors as canopy (v1: about
  1%). Pass `mask_canopy_under_buildings=False` to keep crowns that overhang
  buildings.
- `'ESA WorldCover'`, `'COPERNICUS'` and `'FABDEM'` no longer use Earth
  Engine even when it is available. The data is the same; it is read at
  native resolution instead of through an Earth Engine export, so values can
  differ slightly at cell edges. FABDEM remains CC BY-NC-SA 4.0
  (non-commercial). No global DEM removes buildings in high-rise cores; in
  such areas prefer national lidar or `'Flat'`. Networks with an allow-list
  now need to permit copernicus-dem-30m.s3.amazonaws.com,
  esa-worldcover.s3.eu-central-1.amazonaws.com, prd-tnm.s3.amazonaws.com,
  dataforgood-fb-data.s3.amazonaws.com and data.bris.ac.uk.

## 1.7.0 (2026-10-05)

### Breaking

- **`make_surface_face_key` no longer takes `face_index`.** The fourth,
  required positional parameter is gone, so any external caller passing it
  raises `TypeError`; the emitted key also loses its trailing `:i<index>`
  segment. The index was the face's position in whatever enumeration minted
  the key, which made the key depend on enumeration *order* --
  `create_voxel_mesh` emits faces direction-major while a voxel walk goes
  voxel-major, so the two minted different keys for the same face on any
  building larger than one voxel, and a selector resolved against one
  producer matched nothing when drawn by the other. Building id, centroid
  and normal already identify a face uniquely.

  Migration: drop the argument. Keys already stored by an application do
  not need rewriting -- `surface_zone_mask` normalizes both sides of every
  face-key comparison, so an old-format key still resolves to its face.
  Applications doing their own raw key comparisons should route them
  through `normalize_surface_face_key`.

  Versioned as a minor bump rather than a major one only because the 2.0.0
  slot below belongs to an abandoned bump that this line was reverted from
  (see `947bac2`); by semver this break warrants a major, and the
  maintainer may want to renumber before publishing.

### Added

- `voxcity.geoprocessor.normalize_surface_face_key(key)` — reduces a face
  key to its order-independent form by stripping a legacy trailing
  `:i<index>`. Applied to both sides of every face-key comparison in
  `surface_zone_mask`, so keys minted before the change above keep
  resolving. `surface_face_meta_version` deliberately stays at 1: a cached
  mesh restored from a saved session can carry old-format keys, and
  normalization reconciles that on read without invalidating the cache.

### Fixed

- **GSI DEM: the 10 m fallback now actually runs, and partial 5 m coverage
  yields a uniform 10 m raster.** The downloader requested the tile set
  `dem10b`, but GSI serves DEM10B at `/xyz/dem/`, so every 10 m request 404'd
  and an area without full 5 m coverage came back mostly no-data — which
  `create_dem_grid_from_geotiff_polygon` turns into 0 m, rendering as a
  sea-level plain with the 5 m region standing on it as a cliff-edged plateau.
  Separately, patching 10 m pixels into the 5 m grid is no longer done at all:
  where the 5 m products leave a gap the 10 m product can fill, the whole area
  is written at 10 m instead. Mixing them put steps of up to 22 m into terrain
  whose real pixel-to-pixel gradient peaked at 8 m. Gaps the 10 m product also
  lacks (sea, outside Japan) do not trigger the switch, so coastal areas keep
  their 5 m surface.

## 1.6.3 (2026-08-22)

### Changed

- Python support widened to `>=3.10,<3.14`. Google Colab now ships Python
  3.13, which the previous `<3.13` cap silently excluded — `pip install
  voxcity` there failed with "No matching distribution found". The full
  dependency set (including `numba`/`llvmlite` and the optional `taichi`
  GPU extra) resolves and the test suite passes on 3.13.

## 2.0.0 (2026-07-21)

### Breaking

- **HDF5 format v3 (`voxcity_results.v3`) is required by the loader.**
  Files written by VoxCity 1.x no longer load; convert them once with
  `voxcity.io.migrate_h5(src, dst)` or `python -m voxcity.migrate FILE ...`.
  v3 files are self-describing: root/group/dataset `axes` attributes,
  `rotation_angle` (derived from geometry at save time), and a structured
  `rectangle_vertices` dataset.
- Saving now errors if `extras['rotation_angle']` disagrees with the angle
  derived from `rectangle_vertices` by more than 0.1 degrees.

### Added

- `voxcity.direction_to_axis_vector(azimuth_deg, elevation_deg, rotation_angle_deg)`
  — the single public azimuth-to-axis-vector mapping (compass azimuth,
  component 0 = north). Broadcasts over arrays.
- `voxcity.check_axes(file_or_attrs)` — assert a file declares the
  `north,east,up` contract.
- `voxcity.GridProjector.from_city(city)` / `.from_h5(path)` — lon/lat <-> cell
  without hand-assembling a `GridGeom`.
- `VoxCity.to_xarray()` — zero-copy named-dimension view
  (dims `("north", "east", "up")`, cell-centre metre coordinates).
- `python -m voxcity.migrate` — batch converter with provenance attrs
  (`migrated_from`, `geometry_source`).
- Empirical orientation guard test (NE-corner building -> high-i/high-j),
  the permanent version of the check that caught the `voxcity_vwind`
  axis-swap incident.

### Changed

- Solar simulators (`radiation.py`, `sky.py`, `common/geometry.py`) build
  direction vectors via `direction_to_axis_vector`. Outputs are
  bit-identical, except the SVF ray fan may differ by <=1 ulp (azimuth
  generation moved from radians to degrees).
