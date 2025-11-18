import { useRef, useEffect } from 'react';
import type { CaptionSegment } from '../../types';
import clsx from 'clsx';

interface TimelineProps {
  segments: CaptionSegment[];
  currentTime: number;
  duration: number;
  selectedIndex: number | null;
  onSegmentClick: (index: number) => void;
  onSeek: (time: number) => void;
}

export default function Timeline({
  segments,
  currentTime,
  duration,
  selectedIndex,
  onSegmentClick,
  onSeek
}: TimelineProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  // Format time for display
  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  // Calculate position from time
  const timeToPercent = (time: number) => {
    if (!duration) return 0;
    return (time / duration) * 100;
  };

  // Handle timeline click
  const handleTimelineClick = (e: React.MouseEvent) => {
    if (!containerRef.current || !duration) return;

    const rect = containerRef.current.getBoundingClientRect();
    const clickX = e.clientX - rect.left;
    const percent = clickX / rect.width;
    const time = percent * duration;

    onSeek(Math.max(0, Math.min(duration, time)));
  };

  // Generate time markers
  const getTimeMarkers = () => {
    if (!duration) return [];

    const markers = [];
    const interval = duration > 300 ? 60 : duration > 60 ? 10 : 5;

    for (let i = 0; i <= duration; i += interval) {
      markers.push(i);
    }

    return markers;
  };

  return (
    <div className="h-full flex flex-col p-2">
      {/* Time markers */}
      <div className="relative h-6 text-xs text-gray-500">
        {getTimeMarkers().map(time => (
          <span
            key={time}
            className="absolute transform -translate-x-1/2"
            style={{ left: `${timeToPercent(time)}%` }}
          >
            {formatTime(time)}
          </span>
        ))}
      </div>

      {/* Timeline track */}
      <div
        ref={containerRef}
        className="flex-1 relative bg-gray-700 rounded cursor-pointer"
        onClick={handleTimelineClick}
      >
        {/* Segments */}
        {segments.map((segment, index) => {
          const left = timeToPercent(segment.start);
          const width = timeToPercent(segment.end) - left;

          return (
            <div
              key={index}
              className={clsx(
                'timeline-segment absolute top-1 bottom-1 rounded cursor-pointer',
                selectedIndex === index ? 'bg-blue-500 selected' : 'bg-green-600 hover:bg-green-500'
              )}
              style={{
                left: `${left}%`,
                width: `${Math.max(width, 0.5)}%`
              }}
              onClick={(e) => {
                e.stopPropagation();
                onSegmentClick(index);
              }}
              title={segment.text}
            />
          );
        })}

        {/* Playhead */}
        <div
          className="absolute top-0 bottom-0 w-0.5 bg-red-500 pointer-events-none z-10"
          style={{ left: `${timeToPercent(currentTime)}%` }}
        >
          <div className="absolute -top-1 left-1/2 transform -translate-x-1/2 w-2 h-2 bg-red-500 rotate-45" />
        </div>
      </div>

      {/* Current time display */}
      <div className="text-center text-sm text-gray-400 mt-1">
        {formatTime(currentTime)} / {formatTime(duration || 0)}
      </div>
    </div>
  );
}
