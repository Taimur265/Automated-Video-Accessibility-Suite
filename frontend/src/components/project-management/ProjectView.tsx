import { useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Upload, Play, FileText, Languages, AudioLines, Shield,
  Loader2, CheckCircle, Clock, AlertCircle
} from 'lucide-react';
import { projectsApi, transcriptionApi, translationApi, audioDescriptionApi, complianceApi } from '../../services/api';
import type { Video, Transcription } from '../../types';

export default function ProjectView() {
  const { projectId } = useParams<{ projectId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);

  const { data: project } = useQuery({
    queryKey: ['project', projectId],
    queryFn: () => projectsApi.get(Number(projectId)).then(res => res.data),
    enabled: !!projectId
  });

  const { data: videos } = useQuery({
    queryKey: ['videos', projectId],
    queryFn: () => projectsApi.getVideos(Number(projectId)).then(res => res.data),
    enabled: !!projectId
  });

  const uploadVideo = async (file: File) => {
    setUploading(true);
    try {
      await projectsApi.uploadVideo(Number(projectId), file);
      queryClient.invalidateQueries({ queryKey: ['videos', projectId] });
    } finally {
      setUploading(false);
    }
  };

  const startTranscription = useMutation({
    mutationFn: (videoId: number) => transcriptionApi.start(videoId),
    onSuccess: (response) => {
      navigate(`/editor/${response.data.id}`);
    }
  });

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      uploadVideo(file);
    }
  };

  if (!project) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold mb-2">{project.name}</h1>
        {project.description && (
          <p className="text-gray-400">{project.description}</p>
        )}
      </div>

      {/* Upload Section */}
      <div className="bg-gray-800 rounded-lg p-6 mb-6">
        <h2 className="text-lg font-semibold mb-4">Upload Video</h2>
        <input
          ref={fileInputRef}
          type="file"
          accept="video/*"
          onChange={handleFileSelect}
          className="hidden"
        />
        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 px-4 py-2 rounded-lg transition-colors"
        >
          {uploading ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Upload className="w-4 h-4" />
          )}
          {uploading ? 'Uploading...' : 'Upload Video'}
        </button>
      </div>

      {/* Videos List */}
      <div className="bg-gray-800 rounded-lg p-6">
        <h2 className="text-lg font-semibold mb-4">Videos</h2>
        {videos && videos.length > 0 ? (
          <div className="space-y-4">
            {videos.map((video: Video) => (
              <VideoCard
                key={video.id}
                video={video}
                onTranscribe={() => startTranscription.mutate(video.id)}
              />
            ))}
          </div>
        ) : (
          <p className="text-gray-400 text-center py-8">
            No videos uploaded yet. Upload a video to get started.
          </p>
        )}
      </div>
    </div>
  );
}

function VideoCard({ video, onTranscribe }: { video: Video; onTranscribe: () => void }) {
  const queryClient = useQueryClient();

  const { data: transcriptions } = useQuery({
    queryKey: ['transcriptions', video.id],
    queryFn: () => transcriptionApi.getByVideo(video.id).then(res => res.data)
  });

  const formatDuration = (seconds?: number) => {
    if (!seconds) return '--:--';
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const formatFileSize = (bytes: number) => {
    const mb = bytes / (1024 * 1024);
    return `${mb.toFixed(1)} MB`;
  };

  return (
    <div className="border border-gray-700 rounded-lg p-4">
      <div className="flex items-start justify-between mb-3">
        <div>
          <h3 className="font-medium">{video.filename}</h3>
          <div className="flex items-center gap-4 text-sm text-gray-400 mt-1">
            <span>{formatDuration(video.duration)}</span>
            <span>{video.resolution || 'Unknown'}</span>
            <span>{formatFileSize(video.file_size)}</span>
          </div>
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex flex-wrap gap-2">
        {(!transcriptions || transcriptions.length === 0) ? (
          <button
            onClick={onTranscribe}
            className="flex items-center gap-1 bg-blue-600 hover:bg-blue-700 px-3 py-1.5 rounded text-sm transition-colors"
          >
            <FileText className="w-3 h-3" />
            Transcribe
          </button>
        ) : (
          <TranscriptionActions transcriptions={transcriptions} videoId={video.id} />
        )}
      </div>
    </div>
  );
}

function TranscriptionActions({ transcriptions, videoId }: { transcriptions: Transcription[]; videoId: number }) {
  const navigate = useNavigate();
  const latest = transcriptions[0];

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'final':
        return <span className="flex items-center gap-1 text-green-500 text-xs"><CheckCircle className="w-3 h-3" /> Complete</span>;
      case 'processing':
        return <span className="flex items-center gap-1 text-blue-500 text-xs"><Loader2 className="w-3 h-3 animate-spin" /> Processing</span>;
      case 'failed':
        return <span className="flex items-center gap-1 text-red-500 text-xs"><AlertCircle className="w-3 h-3" /> Failed</span>;
      default:
        return <span className="flex items-center gap-1 text-yellow-500 text-xs"><Clock className="w-3 h-3" /> Draft</span>;
    }
  };

  return (
    <div className="flex items-center gap-2">
      {getStatusBadge(latest.status)}
      <button
        onClick={() => navigate(`/editor/${latest.id}`)}
        className="flex items-center gap-1 bg-gray-700 hover:bg-gray-600 px-3 py-1.5 rounded text-sm transition-colors"
      >
        <Play className="w-3 h-3" />
        Edit Captions
      </button>
    </div>
  );
}
