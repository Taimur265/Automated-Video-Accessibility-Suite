import { useEffect, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery, useMutation } from '@tanstack/react-query';
import { Save, Download, Check, Loader2 } from 'lucide-react';
import { transcriptionApi } from '../../services/api';
import { useStore } from '../../store';
import Timeline from './Timeline';
import SegmentEditor from './SegmentEditor';
import VideoPlayer from '../video-player/VideoPlayer';
import type { CaptionFormat } from '../../types';

export default function CaptionEditor() {
  const { transcriptionId } = useParams<{ transcriptionId: string }>();
  const videoRef = useRef<HTMLVideoElement>(null);
  const [exportFormat, setExportFormat] = useState<CaptionFormat>('srt');

  const {
    segments,
    setSegments,
    selectedSegmentIndex,
    setSelectedSegmentIndex,
    currentTime,
    setCurrentTime,
    setIsPlaying
  } = useStore();

  // Fetch transcription
  const { data: transcription, isLoading } = useQuery({
    queryKey: ['transcription', transcriptionId],
    queryFn: () => transcriptionApi.get(Number(transcriptionId)).then(res => res.data),
    enabled: !!transcriptionId
  });

  // Fetch segments
  const { data: segmentsData } = useQuery({
    queryKey: ['segments', transcriptionId],
    queryFn: () => transcriptionApi.getSegments(Number(transcriptionId)).then(res => res.data),
    enabled: !!transcriptionId
  });

  // Load segments into store
  useEffect(() => {
    if (segmentsData?.segments) {
      setSegments(segmentsData.segments);
    }
  }, [segmentsData, setSegments]);

  // Save transcription
  const saveMutation = useMutation({
    mutationFn: () => {
      // Convert segments back to word timestamps format
      const wordTimestamps = segments.flatMap(seg =>
        seg.text.split(' ').map((word, i, arr) => ({
          word,
          start: seg.start + (i * (seg.end - seg.start) / arr.length),
          end: seg.start + ((i + 1) * (seg.end - seg.start) / arr.length),
          confidence: 1.0
        }))
      );
      return transcriptionApi.update(Number(transcriptionId), {
        word_timestamps: wordTimestamps
      });
    }
  });

  // Export captions
  const exportMutation = useMutation({
    mutationFn: () => transcriptionApi.export(Number(transcriptionId), exportFormat)
  });

  // Approve transcription
  const approveMutation = useMutation({
    mutationFn: () => transcriptionApi.approve(Number(transcriptionId))
  });

  // Handle video time update
  const handleTimeUpdate = () => {
    if (videoRef.current) {
      setCurrentTime(videoRef.current.currentTime);
    }
  };

  // Seek video to time
  const seekTo = (time: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = time;
    }
  };

  // Find current segment based on playback time
  useEffect(() => {
    const index = segments.findIndex(
      seg => currentTime >= seg.start && currentTime < seg.end
    );
    if (index !== -1 && index !== selectedSegmentIndex) {
      // Auto-select during playback (optional)
    }
  }, [currentTime, segments, selectedSegmentIndex]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
      </div>
    );
  }

  return (
    <div className="h-screen flex flex-col bg-gray-900">
      {/* Toolbar */}
      <div className="bg-gray-800 border-b border-gray-700 px-4 py-2 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <h2 className="font-semibold">Caption Editor</h2>
          {transcription && (
            <span className="text-sm text-gray-400">
              Language: {transcription.language.toUpperCase()}
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          {/* Export Format */}
          <select
            value={exportFormat}
            onChange={(e) => setExportFormat(e.target.value as CaptionFormat)}
            className="bg-gray-700 border border-gray-600 rounded px-2 py-1 text-sm"
          >
            <option value="srt">SRT</option>
            <option value="vtt">VTT</option>
            <option value="ttml">TTML</option>
            <option value="scc">SCC</option>
          </select>

          {/* Export Button */}
          <button
            onClick={() => exportMutation.mutate()}
            disabled={exportMutation.isPending}
            className="flex items-center gap-1 bg-gray-700 hover:bg-gray-600 px-3 py-1.5 rounded text-sm transition-colors"
          >
            {exportMutation.isPending ? (
              <Loader2 className="w-3 h-3 animate-spin" />
            ) : (
              <Download className="w-3 h-3" />
            )}
            Export
          </button>

          {/* Save Button */}
          <button
            onClick={() => saveMutation.mutate()}
            disabled={saveMutation.isPending}
            className="flex items-center gap-1 bg-blue-600 hover:bg-blue-700 px-3 py-1.5 rounded text-sm transition-colors"
          >
            {saveMutation.isPending ? (
              <Loader2 className="w-3 h-3 animate-spin" />
            ) : (
              <Save className="w-3 h-3" />
            )}
            Save
          </button>

          {/* Approve Button */}
          <button
            onClick={() => approveMutation.mutate()}
            disabled={approveMutation.isPending}
            className="flex items-center gap-1 bg-green-600 hover:bg-green-700 px-3 py-1.5 rounded text-sm transition-colors"
          >
            {approveMutation.isPending ? (
              <Loader2 className="w-3 h-3 animate-spin" />
            ) : (
              <Check className="w-3 h-3" />
            )}
            Approve
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Video and Timeline */}
        <div className="flex-1 flex flex-col">
          {/* Video Player */}
          <div className="flex-1 bg-black flex items-center justify-center p-4">
            <VideoPlayer
              ref={videoRef}
              onTimeUpdate={handleTimeUpdate}
              onPlay={() => setIsPlaying(true)}
              onPause={() => setIsPlaying(false)}
              segments={segments}
              currentTime={currentTime}
            />
          </div>

          {/* Timeline */}
          <div className="h-32 bg-gray-800 border-t border-gray-700">
            <Timeline
              segments={segments}
              currentTime={currentTime}
              duration={videoRef.current?.duration || 0}
              selectedIndex={selectedSegmentIndex}
              onSegmentClick={(index) => {
                setSelectedSegmentIndex(index);
                seekTo(segments[index].start);
              }}
              onSeek={seekTo}
            />
          </div>
        </div>

        {/* Segment Editor Panel */}
        <div className="w-96 bg-gray-800 border-l border-gray-700 overflow-y-auto">
          <SegmentEditor
            segments={segments}
            selectedIndex={selectedSegmentIndex}
            onSelect={setSelectedSegmentIndex}
            onSeek={seekTo}
          />
        </div>
      </div>
    </div>
  );
}
