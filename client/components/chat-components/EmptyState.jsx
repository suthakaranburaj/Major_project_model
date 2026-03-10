import { FileText, Sparkles, Activity, ShieldCheck } from "lucide-react";

export default function EmptyState({ setMessage }) {
  const suggestedPrompts = [
    {
      icon: Activity,
      title: "Interpret ECG image",
      subtitle: "Explain rhythm and confidence",
      query: "Analyze this ECG and summarize the findings",
    },
    {
      icon: FileText,
      title: "Explain a symptom",
      subtitle: "Get medical context and next steps",
      query: "Explain palpitations and when to seek care",
    },
    {
      icon: Sparkles,
      title: "Summarize report",
      subtitle: "Generate patient-friendly summary",
      query: "Summarize the ECG report for a patient",
    },
    {
      icon: ShieldCheck,
      title: "Privacy & consent",
      subtitle: "How federated learning protects data",
      query: "Explain how federated learning protects patient data",
    },
  ];

  return (
    <div className="flex items-center justify-center h-full p-8">
      <div className="text-center max-w-2xl">
        <div className="w-20 h-20 bg-gradient-to-br from-emerald-500 to-green-600 rounded-2xl flex items-center justify-center mx-auto mb-8 shadow-xl shadow-emerald-500/20">
          <Activity className="w-10 h-10 text-white" />
        </div>
        <h1 className="text-4xl font-bold text-slate-900 dark:text-slate-100 mb-4">
          ECG Analysis, Explained
        </h1>
        <p className="text-lg text-slate-600 dark:text-slate-400 mb-12">
          Upload an ECG image or ask a clinical question. You’ll get a
          confidence score, triage guidance, and a clear summary.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 max-w-4xl mx-auto">
          {suggestedPrompts.map((prompt, i) => {
            const Icon = prompt.icon;
            return (
              <button
                key={i}
                onClick={() => setMessage(prompt.query)}
                className="group p-4 bg-white/70 dark:bg-slate-800/70 rounded-xl hover:bg-white dark:hover:bg-slate-700 transition-all duration-200 text-left border border-slate-200/70 dark:border-slate-700/70 hover:border-emerald-300 dark:hover:border-emerald-700 shadow-sm hover:shadow-md"
              >
                <div className="flex items-start space-x-3">
                  <div className="w-9 h-9 bg-emerald-50 dark:bg-emerald-900/30 rounded-lg flex items-center justify-center group-hover:scale-110 transition-transform">
                    <Icon className="w-4 h-4 text-emerald-600 dark:text-emerald-300" />
                  </div>
                  <div>
                    <h3 className="text-sm font-medium text-slate-900 dark:text-slate-100 mb-1">
                      {prompt.title}
                    </h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {prompt.subtitle}
                    </p>
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
