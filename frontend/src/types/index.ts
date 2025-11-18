export interface Project {
  id: number;
  name: string;
  description?: string;
  source_language: string;
  target_languages: string[];
  accessibility_features: string[];
  compliance_requirements: string[];
  status: string;
  deadline?: string;
  created_at: string;
  updated_at?: string;
}

export interface Video {
  id: number;
  project_id: number;
  filename: string;
  storage_path: string;
  duration?: number;
  original_language?: string;
  resolution?: string;
  file_size: number;
  created_at: string;
}

export interface Transcription {
  id: number;
  video_id: number;
  language: string;
  full_text?: string;
  word_timestamps?: WordTimestamp[];
  speaker_labels?: SpeakerSegment[];
  confidence_score?: number;
  status: string;
  editor_notes?: string;
  created_at: string;
  updated_at?: string;
}

export interface WordTimestamp {
  word: string;
  start: number;
  end: number;
  confidence: number;
}

export interface SpeakerSegment {
  speaker_id: string;
  start: number;
  end: number;
}

export interface CaptionSegment {
  text: string;
  start: number;
  end: number;
  words?: WordTimestamp[];
}

export interface CaptionTrack {
  id: number;
  transcription_id: number;
  format: string;
  styling_config?: Record<string, unknown>;
  file_path?: string;
  platform_target?: string;
  created_at: string;
}

export interface Translation {
  id: number;
  source_transcription_id: number;
  target_language: string;
  translated_text?: string;
  translated_timestamps?: CaptionSegment[];
  translation_method?: string;
  cultural_adaptations?: Record<string, unknown>[];
  status: string;
  created_at: string;
  updated_at?: string;
}

export interface AudioDescription {
  id: number;
  video_id: number;
  description_script?: DescriptionSegment[];
  voice_config?: Record<string, unknown>;
  audio_file_path?: string;
  status: string;
  reviewer_notes?: string;
  created_at: string;
  updated_at?: string;
}

export interface DescriptionSegment {
  text: string;
  start_time: number;
  end_time: number;
}

export interface ComplianceReport {
  id: number;
  video_id: number;
  standard: string;
  overall_score?: number;
  issues_found?: ComplianceIssue[];
  recommendations?: string[];
  report_file_path?: string;
  created_at: string;
}

export interface ComplianceIssue {
  guideline?: string;
  type?: string;
  severity: string;
  description: string;
  timestamp?: number;
  recommendation?: string;
  resolved?: boolean;
}

export type CaptionFormat = 'srt' | 'vtt' | 'ttml' | 'scc';
