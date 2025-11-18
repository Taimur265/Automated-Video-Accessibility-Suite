import { Outlet, Link } from 'react-router-dom';
import { Film, Home, Settings } from 'lucide-react';

export default function Layout() {
  return (
    <div className="min-h-screen bg-gray-900 text-white">
      {/* Header */}
      <header className="bg-gray-800 border-b border-gray-700">
        <div className="container mx-auto px-4 py-3 flex items-center justify-between">
          <Link to="/dashboard" className="flex items-center gap-2 text-xl font-bold">
            <Film className="w-6 h-6 text-blue-500" />
            Video Accessibility Suite
          </Link>

          <nav className="flex items-center gap-4">
            <Link
              to="/dashboard"
              className="flex items-center gap-1 text-gray-300 hover:text-white transition-colors"
            >
              <Home className="w-4 h-4" />
              Dashboard
            </Link>
            <button className="p-2 text-gray-300 hover:text-white transition-colors">
              <Settings className="w-5 h-5" />
            </button>
          </nav>
        </div>
      </header>

      {/* Main content */}
      <main>
        <Outlet />
      </main>
    </div>
  );
}
