import { MessageSquare, Edit3, Trash2 } from "lucide-react";

export default function SectionItem({
  section,
  currentSection,
  editingSection,
  editTitle,
  hoveredSection,
  onSelectSection,
  onStartEditing,
  onSaveTitle,
  onDeleteSection,
  setEditTitle,
  setHoveredSection,
  formatTime,
  onCancelEditing,
}) {
  return (
    <div
      className={`group relative flex items-center p-2 rounded-lg cursor-pointer transition-all duration-200 ${
        currentSection?._id === section?._id
          ? "bg-emerald-50 dark:bg-emerald-500/10 border border-emerald-200/60 dark:border-emerald-800/60"
          : "hover:bg-slate-100 dark:hover:bg-slate-800/60"
      }`}
      onClick={() => onSelectSection(section)}
      onMouseEnter={() => setHoveredSection(section?._id)}
      onMouseLeave={() => setHoveredSection(null)}
    >
      <div className="w-9 h-9 rounded-lg bg-white dark:bg-slate-800 border border-slate-200/70 dark:border-slate-700/70 flex items-center justify-center mr-3 shrink-0">
        <MessageSquare className="w-4 h-4 text-slate-500" />
      </div>

      {editingSection === section?._id ? (
        <input
          type="text"
          value={editTitle}
          onChange={(e) => setEditTitle(e.target.value)}
          onBlur={onSaveTitle}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              onSaveTitle();
            } else if (e.key === "Escape") {
              if (typeof onCancelEditing === "function") onCancelEditing();
            }
          }}
          className="flex-1 text-sm bg-transparent border-none outline-none text-slate-900 dark:text-slate-100"
          autoFocus
        />
      ) : (
        <div className="flex-1 min-w-0">
          <div className="text-sm font-medium text-slate-900 dark:text-slate-100 truncate">
            {section?.title == null ? "New Chat" : section?.title}
          </div>
          {section?.updatedAt && (
            <div className="text-xs text-slate-500 dark:text-slate-400">
              {formatTime(section?.updatedAt)}
            </div>
          )}
        </div>
      )}

      {(hoveredSection === section?._id ||
        currentSection?._id === section?._id) &&
        editingSection !== section?._id && (
          <div className="flex items-center space-x-1 opacity-0 group-hover:opacity-100 transition-opacity">
            <button
              onClick={(e) => onStartEditing(section, e)}
              className="p-1 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors rounded"
            >
              <Edit3 className="w-3 h-3" />
            </button>
            <button
              onClick={(e) => onDeleteSection(section?._id, e)}
              className="p-1 text-slate-400 hover:text-red-500 transition-colors rounded"
            >
              <Trash2 className="w-3 h-3" />
            </button>
          </div>
        )}
    </div>
  );
}
