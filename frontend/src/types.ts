import type { Feature, FeatureCollection as GeoJSONFeatureCollection, Geometry } from 'geojson'

export type Page = 'Interactive Map' | 'Risk Analysis' | 'Scenario Analysis' | 'Neighborhoods' | 'OSM Layers' | 'Reports'
export type District = 'Kadıköy' | 'Üsküdar'
export type DistrictFilter = District | 'İki ilçe'
export type OSMFeatureLayer = 'buildings' | 'facilities' | 'roads'

export interface NeighborhoodMetrics {
	area_km2_geometry: number
	people_per_km2_geometry: number
	osm_building_count_unique: number
	osm_buildings_per_km2: number
	hospital_road_proxy_km: number | null
	fire_station_road_proxy_km: number | null
	road_status: string
	building_data_source: string
	geometry_source: string
	afad_hazard_status: string
}

export interface Scenario2019 {
	code: string
	title: string
	year: number
	magnitude: number
	time_of_day: string
	source_uavt_code: string
	source_neighborhood_name: string
	population_2025_at_source: number
	very_heavy_buildings: number
	heavy_buildings: number
	moderate_buildings: number
	light_buildings: number
	heavy_and_very_heavy_total: number
	night_deaths: number
	severe_injuries: number
	hospital_treatment: number
	light_injuries: number
	gas_pipeline_damage: number
	water_pipeline_damage: number
	sewage_pipeline_damage: number
	temporary_shelter: number
	source_url: string
	source_attribution: string
	source_status: string
	disclaimer: string
}

export interface AfadPointSample {
	neighborhood_id: string
	neighborhood_name: string
	district: District
	latitude: number
	longitude: number
	parameter: string
	value: number
	unit: string
	afad_address_district: string | null
	afad_address_neighborhood: string | null
	queried_at: string
	source_url: string
	disclaimer: string
}

export interface PriorityIndexProfile {
	key: string
	label: string
	weights: {
		scenario_impact: number
		exposure: number
		access_gap: number
	}
	rationale: string
}

export interface PriorityIndexResult {
	neighborhood_id: string
	district: District
	name: string
	components: {
		scenario_impact: number | null
		exposure: number | null
		access_gap: number | null
	}
	score_by_profile: Record<string, number | null>
	rank_by_profile: Record<string, number | null>
	rank_min: number | null
	rank_max: number | null
	missing_inputs: string[]
}

export interface PriorityIndexResponse {
	total_count: number
	scored_count: number
	unscored_count: number
	normalization_note: string
	data_vintage_note: string
	disclaimer: string
	profiles: PriorityIndexProfile[]
	results: PriorityIndexResult[]
}

export interface NeighborhoodProperties {
	id: string
	district: District
	municipality_code: string
	name: string
	population_2025: number
	area_km2: number
	population_per_km2: number
	geometry_source: string
	population_source: string
	metrics: NeighborhoodMetrics | null
	scenario_2019: Scenario2019 | null
}

export type NeighborhoodFeature = Feature<Geometry, NeighborhoodProperties>

export interface NeighborhoodMetadata {
	count: number
	district_filter: District | null
	notes: string[]
}

export type NeighborhoodFeatureCollection = GeoJSONFeatureCollection<Geometry, NeighborhoodProperties> & {
	features: NeighborhoodFeature[]
	metadata: NeighborhoodMetadata
}

export interface OSMFeatureProperties {
	source_batch_id: string
	attributes: Record<string, unknown>
	osm_element?: 'node' | 'way' | 'relation'
	osm_id?: number
	facility_type?: 'hospital' | 'fire_station'
	u?: number
	v?: number
	key?: number
	oneway?: boolean
	length_m?: number
}

export interface OSMFeatureCollectionMetadata {
	count: number
	bbox: [number, number, number, number]
	limit: number
	truncated: boolean
	notes: string[]
}

export type OSMFeatureCollection = GeoJSONFeatureCollection<Geometry, OSMFeatureProperties> & {
	metadata: OSMFeatureCollectionMetadata
}

export interface HealthResponse {
	status: string
	database: string
}

export interface ResourceState<T> {
	status: 'idle' | 'loading' | 'success' | 'error'
	data: T | null
	error: string | null
}