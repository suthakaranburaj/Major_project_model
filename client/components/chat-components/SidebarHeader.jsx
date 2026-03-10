import { Plus, HeartPulse } from "lucide-react";

export default function SidebarHeader({ onClickBack, createNewSection }) {
  return (
    <div className="p-4">
      <div className="flex items-center gap-3 mb-4">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-500 to-green-600 flex items-center justify-center shadow-lg shadow-emerald-500/20">
          <HeartPulse className="w-5 h-5 text-white" />
        </div>
        <div>
          <p className="text-sm font-semibold text-slate-900 dark:text-white">
            Cardio Assist
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Federated ECG Chat
          </p>
        </div>
      </div>
      <button
        onClick={onClickBack}
        className="w-full flex items-center justify-center px-3 py-2.5 text-sm font-medium text-red-700 dark:text-red-300 bg-white dark:bg-red-700/80 border border-red-200 dark:border-red-600/80 rounded-lg hover:bg-red-50 dark:hover:bg-red-700 transition-colors duration-200 mb-2"
      >
        {"<-  "}Back
      </button>
      <button
        onClick={createNewSection}
        className="w-full flex items-center justify-center px-3 py-2.5 text-sm font-semibold text-white bg-gradient-to-r from-emerald-600 to-green-600 border border-emerald-500/50 rounded-lg hover:from-emerald-700 hover:to-green-700 transition-all duration-200 shadow-sm"
      >
        <Plus className="w-4 h-4 mr-2" />
        New chat
      </button>
    </div>
  );
}
