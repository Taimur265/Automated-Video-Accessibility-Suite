import axios from 'axios';
import type {
  Project,
  Video,
  Transcription,
  Translation,
  AudioDescription,
  ComplianceReport,
  CaptionFormat,
  CaptionSegment
} from '../types';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json'
  }
});

// Project APIs
export const projectsApi = {
  create: (data: Partial<Project>) =>
    api.post<Project>('/projects/', data),

  list: (params?: { skip?: number; limit?: number; status?: string }) =>
    api.get<Project[]>('/projects/', { params }),

  get: (id: number) =>
    api.get<Project>(`/projects/${id}`),

  update: (id: number, data: Partial<Project>) =>
    api.patch<Project>(`/projects/${id}`, data),

  delete: (id: number) =>
    api.delete(`/projects/${id}`),

  uploadVideo: (projectId: number, file: File, language?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    if (language) formData.append('original_language', language);
    return api.post<Video>(`/projects/${projectId}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },

  getVideos: (projectId: number) =>
    api.get<Video[]>(`/projects/${projectId}/videos`),

  getStatus: (projectId: number) =>
    api.get(`/projects/${projectId}/status`)
};

// Transcription APIs
export const transcriptionApi = {
  start: (videoId: number, language: string = 'en') =>
    api.post<Transcription>('/transcription/start', { video_id: videoId, language }),

  get: (id: number) =>
    api.get<Transcription>(`/transcription/${id}`),

  getByVideo: (videoId: number) =>
    api.get<Transcription[]>(`/transcription/video/${videoId}`),

  update: (id: number, data: Partial<Transcription>) =>
    api.patch<Transcription>(`/transcription/${id}`, data),

  approve: (id: number) =>
    api.post<Transcription>(`/transcription/${id}/approve`),

  export: (id: number, format: CaptionFormat, styling?: Record<string, unknown>) =>
    api.post(`/transcription/${id}/export`, null, { params: { format }, data: styling }),

  getSegments: (id: number) =>
    api.get<{ segments: CaptionSegment[] }>(`/transcription/${id}/segments`)
};

// Translation APIs
export const translationApi = {
  getLanguages: () =>
    api.get<Record<string, string>>('/translation/languages'),

  create: (transcriptionId: number, targetLanguage: string, method: string = 'ai') =>
    api.post<Translation>('/translation/', {
      source_transcription_id: transcriptionId,
      target_language: targetLanguage,
      translation_method: method
    }),

  get: (id: number) =>
    api.get<Translation>(`/translation/${id}`),

  getByTranscription: (transcriptionId: number) =>
    api.get<Translation[]>(`/translation/transcription/${transcriptionId}`),

  update: (id: number, data: Partial<Translation>) =>
    api.patch<Translation>(`/translation/${id}`, data),

  export: (id: number, format: string = 'srt') =>
    api.post(`/translation/${id}/export`, null, { params: { format } })
};

// Audio Description APIs
export const audioDescriptionApi = {
  generate: (videoId: number) =>
    api.post<AudioDescription>('/audio-description/generate', { video_id: videoId }),

  get: (id: number) =>
    api.get<AudioDescription>(`/audio-description/${id}`),

  getByVideo: (videoId: number) =>
    api.get<AudioDescription[]>(`/audio-description/video/${videoId}`),

  update: (id: number, data: Partial<AudioDescription>) =>
    api.patch<AudioDescription>(`/audio-description/${id}`, data),

  generateAudio: (id: number, voiceConfig?: Record<string, unknown>) =>
    api.post(`/audio-description/${id}/generate-audio`, voiceConfig),

  validate: (id: number) =>
    api.post(`/audio-description/${id}/validate`)
};

// Compliance APIs
export const complianceApi = {
  check: (videoId: number, standard: string) =>
    api.post<ComplianceReport>('/compliance/check', { video_id: videoId, standard }),

  get: (id: number) =>
    api.get<ComplianceReport>(`/compliance/${id}`),

  getByVideo: (videoId: number) =>
    api.get<ComplianceReport[]>(`/compliance/video/${videoId}`),

  getIssues: (reportId: number, severity?: string) =>
    api.get(`/compliance/${reportId}/issues`, { params: { severity } }),

  resolveIssue: (reportId: number, issueIndex: number, note?: string) =>
    api.post(`/compliance/${reportId}/issues/${issueIndex}/resolve`, { resolution_note: note }),

  getStandards: () =>
    api.get('/compliance/standards')
};

// Export APIs
export const exportApi = {
  download: (filename: string) =>
    `/api/export/download/${filename}`,

  getAllAssets: (videoId: number) =>
    api.get(`/export/video/${videoId}/all`),

  hostCaption: (trackId: number) =>
    api.post(`/export/caption-track/${trackId}/host`),

  getEmbedCodes: (videoId: number) =>
    api.get(`/export/embed-code/${videoId}`),

  forYouTube: (videoId: number) =>
    api.post(`/export/youtube/${videoId}`)
};

export default api;
