export interface CellProperties {
  cell_id: string;
  ward_id: string | null;
  susceptibility_score: number;
  rank_band: number;
  rank_band_en: string;
  rank_band_ta: string;
  confidence_band_en: string;
  confidence_band_ta: string;
  uncertainty: number;
  elevation_m_synthetic: number;
  hand_m: number;
  twi: number;
  dist_to_water_m: number;
  imperviousness: number;
  population_density_per_km2: number;
  is_depression: boolean;
  synthetic_demo: boolean;
}

export interface WithinWardDistribution {
  min: number;
  p25: number;
  median: number;
  p75: number;
  max: number;
  std: number;
}

export interface TopReason {
  feature: string;
  contribution: number;
  text_en: string;
  text_ta: string;
}

export interface WardProperties {
  ward_id: string;
  ward_name_en: string;
  ward_name_ta: string;
  zone_name_en: string;
  zone_name_ta: string;
  synthetic_demo: boolean;
  n_cells: number;
  area_km2?: number;
  estimated_population?: number;
  susceptibility_area_weighted?: number;
  susceptibility_population_weighted?: number;
  uncertainty_mean?: number;
  uncertainty_max?: number;
  within_ward_distribution?: WithinWardDistribution;
  top_reasons?: TopReason[];
  warning?: string;
}

export interface FloodEventProperties {
  event_id: string;
  label_en: string;
  label_ta: string;
  source: string;
  synthetic_demo: boolean;
}

export interface CitizenReportProperties {
  report_id: string;
  event_id: string;
  depth_category: "ankle" | "knee" | "waist";
  verification_status: "unverified" | "community_confirmed" | "verified";
  timestamp: string;
  photo_redacted: boolean;
  synthetic_demo: boolean;
}

export interface GeoJSONFeatureCollection<P> {
  type: "FeatureCollection";
  features: Array<{
    type: "Feature";
    geometry: GeoJSON.Geometry;
    properties: P;
  }>;
}

export const RANK_COLORS = ["#cfe8df", "#8fd0b4", "#f2cf63", "#ef9143", "#d4453a"];
