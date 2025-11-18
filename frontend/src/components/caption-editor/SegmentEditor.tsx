import { useRef, useEffect } from 'react';
import { Trash2, Plus, Play } from 'lucide-react';
import { useStore } from '../../store';
import type { CaptionSegment } from '../../types';
import clsx from 'clsx';

interface SegmentEditorProps {
  segments: CaptionSegment[];
  selectedIndex: number | null;
  onSelect: (index: number | null) => void;
  onSeek: (time: number) => void;
}

export default function SegmentEditor({
  segments,
  selectedIndex,
  onSelect,
  onSeek
}: SegmentEditorProps) {
  const { updateSegment, addSegment, deleteSegment } = useStore();
  const selectedRef = useRef<HTMLDivElement>(null);

  // Scroll selected segment into view
  useEffect(() => {
    if (selectedRef.current) {
      selectedRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }, [selectedIndex]);

  // Format time for input
  const formatTimeInput = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = (seconds % 60).toFixed(2);
    return `${mins}:${secs.padStart(5, '0')}`;
  };

  // Parse time input to seconds
  const parseTimeInput = (value: string) => {
    const [mins, secs] = value.split(':').map(Number);
    return (mins || 0) * 60 + (secs || 0);
  };

  // Add new segment
  const handleAddSegment = () => {
    const lastSegment = segments[segments.length - 1];
    const startTime = lastSegment ? lastSegment.end + 0.1 : 0;

    addSegment({
      text: 'New caption',
      start: startTime,
      end: startTime + 3
    });
  };

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between p-3 border-b border-gray-700">
        <h3 className="font-semibold">Segments ({segments.length})</h3>
        <button
          onClick={handleAddSegment}
          className="flex items-center gap-1 bg-blue-600 hover:bg-blue-700 px-2 py-1 rounded text-sm transition-colors"
        >
          <Plus className="w-3 h-3" />
          Add
        </button>
      </div>

      {/* Segment List */}
      <div className="flex-1 overflow-y-auto">
        {segments.map((segment, index) => (
          <div
            key={index}
            ref={selectedIndex === index ? selectedRef : null}
            className={clsx(
              'p-3 border-b border-gray-700 cursor-pointer transition-colors',
              selectedIndex === index ? 'bg-gray-700' : 'hover:bg-gray-750'
            )}
            onClick={() => onSelect(index)}
          >
            {/* Segment header */}
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs text-gray-400">#{index + 1}</span>
              <div className="flex items-center gap-1">
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onSeek(segment.start);
                  }}
                  className="p-1 text-gray-400 hover:text-white transition-colors"
                  title="Play from here"
                >
                  <Play className="w-3 h-3" />
                </button>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    deleteSegment(index);
                  }}
                  className="p-1 text-gray-400 hover:text-red-500 transition-colors"
                  title="Delete segment"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            </div>

            {/* Text input */}
            <textarea
              value={segment.text}
              onChange={(e) => updateSegment(index, { text: e.target.value })}
              onClick={(e) => e.stopPropagation()}
              className="w-full bg-gray-600 border border-gray-500 rounded px-2 py-1 text-sm resize-none focus:outline-none focus:border-blue-500"
              rows={2}
            />

            {/* Timing inputs */}
            <div className="flex items-center gap-2 mt-2">
              <div className="flex-1">
                <label className="text-xs text-gray-400">Start</label>
                <input
                  type="text"
                  value={formatTimeInput(segment.start)}
                  onChange={(e) => {
                    const time = parseTimeInput(e.target.value);
                    if (!isNaN(time)) {
                      updateSegment(index, { start: time });
                    }
                  }}
                  onClick={(e) => e.stopPropagation()}
                  className="w-full bg-gray-600 border border-gray-500 rounded px-2 py-1 text-xs focus:outline-none focus:border-blue-500"
                />
              </div>
              <div className="flex-1">
                <label className="text-xs text-gray-400">End</label>
                <input
                  type="text"
                  value={formatTimeInput(segment.end)}
                  onChange={(e) => {
                    const time = parseTimeInput(e.target.value);
                    if (!isNaN(time)) {
                      updateSegment(index, { end: time });
                    }
                  }}
                  onClick={(e) => e.stopPropagation()}
                  className="w-full bg-gray-600 border border-gray-500 rounded px-2 py-1 text-xs focus:outline-none focus:border-blue-500"
                />
              </div>
            </div>

            {/* Duration display */}
            <div className="text-xs text-gray-500 mt-1">
              Duration: {(segment.end - segment.start).toFixed(2)}s
            </div>
          </div>
        ))}

        {segments.length === 0 && (
          <div className="p-4 text-center text-gray-400">
            No segments yet. Click "Add" to create one.
          </div>
        )}
      </div>
    </div>
  );
}
