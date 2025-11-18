import { forwardRef, useState } from 'react';
import { Play, Pause, Volume2, VolumeX, Maximize } from 'lucide-react';
import type { CaptionSegment } from '../../types';

interface VideoPlayerProps {
  onTimeUpdate: () => void;
  onPlay: () => void;
  onPause: () => void;
  segments: CaptionSegment[];
  currentTime: number;
  src?: string;
}

const VideoPlayer = forwardRef<HTMLVideoElement, VideoPlayerProps>(
  ({ onTimeUpdate, onPlay, onPause, segments, currentTime, src }, ref) => {
    const [isPlaying, setIsPlaying] = useState(false);
    const [isMuted, setIsMuted] = useState(false);
    const [volume, setVolume] = useState(1);

    // Get current caption
    const currentCaption = segments.find(
      seg => currentTime >= seg.start && currentTime < seg.end
    );

    const handlePlayPause = () => {
      const video = (ref as React.RefObject<HTMLVideoElement>).current;
      if (!video) return;

      if (isPlaying) {
        video.pause();
        setIsPlaying(false);
        onPause();
      } else {
        video.play();
        setIsPlaying(true);
        onPlay();
      }
    };

    const handleVolumeChange = (e: React.ChangeEvent<HTMLInputElement>) => {
      const video = (ref as React.RefObject<HTMLVideoElement>).current;
      const newVolume = parseFloat(e.target.value);
      setVolume(newVolume);
      if (video) {
        video.volume = newVolume;
      }
      setIsMuted(newVolume === 0);
    };

    const toggleMute = () => {
      const video = (ref as React.RefObject<HTMLVideoElement>).current;
      if (!video) return;

      if (isMuted) {
        video.volume = volume || 1;
        setIsMuted(false);
      } else {
        video.volume = 0;
        setIsMuted(true);
      }
    };

    const handleFullscreen = () => {
      const video = (ref as React.RefObject<HTMLVideoElement>).current;
      if (video) {
        video.requestFullscreen();
      }
    };

    return (
      <div className="relative w-full max-w-4xl">
        {/* Video Element */}
        <video
          ref={ref}
          className="w-full rounded-lg"
          onTimeUpdate={onTimeUpdate}
          onPlay={() => {
            setIsPlaying(true);
            onPlay();
          }}
          onPause={() => {
            setIsPlaying(false);
            onPause();
          }}
        >
          {src && <source src={src} />}
          Your browser does not support video playback.
        </video>

        {/* Caption Overlay */}
        {currentCaption && (
          <div className="absolute bottom-16 left-0 right-0 flex justify-center pointer-events-none">
            <div className="bg-black/80 text-white px-4 py-2 rounded text-lg max-w-[80%] text-center">
              {currentCaption.text}
            </div>
          </div>
        )}

        {/* Controls */}
        <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/80 to-transparent p-4">
          <div className="flex items-center gap-4">
            {/* Play/Pause */}
            <button
              onClick={handlePlayPause}
              className="text-white hover:text-blue-400 transition-colors"
            >
              {isPlaying ? (
                <Pause className="w-6 h-6" />
              ) : (
                <Play className="w-6 h-6" />
              )}
            </button>

            {/* Volume */}
            <div className="flex items-center gap-2">
              <button
                onClick={toggleMute}
                className="text-white hover:text-blue-400 transition-colors"
              >
                {isMuted ? (
                  <VolumeX className="w-5 h-5" />
                ) : (
                  <Volume2 className="w-5 h-5" />
                )}
              </button>
              <input
                type="range"
                min="0"
                max="1"
                step="0.1"
                value={isMuted ? 0 : volume}
                onChange={handleVolumeChange}
                className="w-20 h-1 bg-gray-600 rounded-full appearance-none cursor-pointer"
              />
            </div>

            {/* Spacer */}
            <div className="flex-1" />

            {/* Fullscreen */}
            <button
              onClick={handleFullscreen}
              className="text-white hover:text-blue-400 transition-colors"
            >
              <Maximize className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* No video placeholder */}
        {!src && (
          <div className="absolute inset-0 flex items-center justify-center bg-gray-800 rounded-lg">
            <p className="text-gray-400">No video loaded</p>
          </div>
        )}
      </div>
    );
  }
);

VideoPlayer.displayName = 'VideoPlayer';

export default VideoPlayer;
