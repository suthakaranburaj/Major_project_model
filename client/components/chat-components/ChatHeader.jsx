import {
  Menu,
  MoreHorizontal,
  Bot,
  ShieldCheck,
  Wifi,
  WifiOff,
} from "lucide-react";

export default function ChatHeader({
  currentSection,
  isSidebarOpen,
  setIsSidebarOpen,
  isOnline,
  showMenu = true,
}) {
  if (!currentSection) return null;

  return (
    <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200/70 dark:border-slate-800/70 bg-white/80 dark:bg-slate-950/80 backdrop-blur-xl">
      <div className="flex items-center space-x-3">
        {showMenu && (
          <button
            onClick={() => setIsSidebarOpen(!isSidebarOpen)}
            className="p-2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors md:hidden"
          >
            <Menu className="w-5 h-5" />
          </button>
        )}
        <div className="flex items-center space-x-2">
          <div className="w-9 h-9 rounded-full bg-gradient-to-br from-emerald-500 to-green-500 flex items-center justify-center shadow-md shadow-emerald-500/20">
            <Bot className="w-4 h-4 text-white" />
          </div>
          <div>
            <h1 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              {currentSection.title}
            </h1>
            <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
              Privacy-preserving analysis
              {isOnline ? (
                <Wifi className="w-3.5 h-3.5 text-emerald-500" />
              ) : (
                <WifiOff className="w-3.5 h-3.5 text-amber-500" />
              )}
            </div>
          </div>
        </div>
      </div>
      <button className="p-2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors">
        <MoreHorizontal className="w-5 h-5" />
      </button>
    </div>
  );
}
