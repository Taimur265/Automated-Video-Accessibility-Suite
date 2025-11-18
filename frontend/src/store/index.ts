import { create } from 'zustand';
import type { Project, Video, Transcription, CaptionSegment } from '../types';

interface AppState {
  // Current selections
  currentProject: Project | null;
  currentVideo: Video | null;
  currentTranscription: Transcription | null;

  // Editor state
  segments: CaptionSegment[];
  selectedSegmentIndex: number | null;
  isPlaying: boolean;
  currentTime: number;

  // Actions
  setCurrentProject: (project: Project | null) => void;
  setCurrentVideo: (video: Video | null) => void;
  setCurrentTranscription: (transcription: Transcription | null) => void;
  setSegments: (segments: CaptionSegment[]) => void;
  updateSegment: (index: number, segment: Partial<CaptionSegment>) => void;
  addSegment: (segment: CaptionSegment) => void;
  deleteSegment: (index: number) => void;
  setSelectedSegmentIndex: (index: number | null) => void;
  setIsPlaying: (playing: boolean) => void;
  setCurrentTime: (time: number) => void;
}

export const useStore = create<AppState>((set) => ({
  // Initial state
  currentProject: null,
  currentVideo: null,
  currentTranscription: null,
  segments: [],
  selectedSegmentIndex: null,
  isPlaying: false,
  currentTime: 0,

  // Actions
  setCurrentProject: (project) => set({ currentProject: project }),

  setCurrentVideo: (video) => set({ currentVideo: video }),

  setCurrentTranscription: (transcription) => set({ currentTranscription: transcription }),

  setSegments: (segments) => set({ segments }),

  updateSegment: (index, segmentUpdate) => set((state) => {
    const newSegments = [...state.segments];
    newSegments[index] = { ...newSegments[index], ...segmentUpdate };
    return { segments: newSegments };
  }),

  addSegment: (segment) => set((state) => ({
    segments: [...state.segments, segment].sort((a, b) => a.start - b.start)
  })),

  deleteSegment: (index) => set((state) => ({
    segments: state.segments.filter((_, i) => i !== index),
    selectedSegmentIndex: state.selectedSegmentIndex === index ? null : state.selectedSegmentIndex
  })),

  setSelectedSegmentIndex: (index) => set({ selectedSegmentIndex: index }),

  setIsPlaying: (playing) => set({ isPlaying: playing }),

  setCurrentTime: (time) => set({ currentTime: time })
}));
