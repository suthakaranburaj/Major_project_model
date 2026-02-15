import ReactMarkdown from "react-markdown";
import {
  User,
  Bot,
  Volume2,
  AlertCircle,
  Activity,
  TrendingUp,
} from "lucide-react";
import { useState, useRef, useEffect } from "react";

export default function MessageBubble({ chat, formatTime }) {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const speechRef = useRef(null);

  // Function to get message text based on the structure
  const getMessageText = () => {
    console.log(chat, "test");
    if (typeof chat === "string") {
      return chat;
    } else {
      // For AI responses, check different possible fields
      // if (chat.reply) return chat.reply;
      if (chat.message) return chat.message;
      return "No response available";
    }
  };

  // Function to check if we have prediction data
  const hasPredictionData = () => {
    return (
      chat.prediction?.has_prediction || (chat.condition && chat.confidence)
    );
  };

  const handleSpeak = () => {
    const messageText = getMessageText();

    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }

    const utterance = new SpeechSynthesisUtterance(messageText);
    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);

    window.speechSynthesis.speak(utterance);
    speechRef.current = utterance;
  };

  useEffect(() => {
    return () => {
      if (isSpeaking) {
        window.speechSynthesis.cancel();
      }
    };
  }, [isSpeaking]);

  const messageText = getMessageText();

  // If it's a user message, show only the chat
  if (typeof chat === "string") {
    return (
      <div className="flex justify-end">
        <div className="flex max-w-[80%] flex-row-reverse">
          <div className="flex-shrink-0 ml-3">
            <div className="w-8 h-8 rounded-full flex items-center justify-center bg-slate-900 dark:bg-slate-100">
              <User className="w-4 h-4 text-white dark:text-slate-900" />
            </div>
          </div>
          <div className="px-4 py-3 rounded-3xl bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900">
            <div className="whitespace-pre-wrap leading-relaxed">
              <ReactMarkdown>{messageText}</ReactMarkdown>
            </div>
            <div className="flex items-center justify-between mt-2">
              <span className="text-xs opacity-60">
                {/* {formatTime(chat.createdAt)} */}
              </span>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // For AI messages, show the full content with all sections
  const hasPrediction = hasPredictionData();
  const condition = chat.condition || chat.prediction?.class;
  const confidence = chat.confidence || chat.prediction?.confidence;

  return (
    <div className="flex justify-start">
      <div className="flex max-w-[80%] flex-row">
        <div className="flex-shrink-0 mr-3">
          <div className="w-8 h-8 rounded-full flex items-center justify-center bg-gradient-to-r from-emerald-500 to-green-500">
            <Bot className="w-4 h-4 text-white" />
          </div>
        </div>
        <div className="px-4 py-3 rounded-3xl bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-slate-100">
          <div className="whitespace-pre-wrap leading-relaxed">
            <ReactMarkdown>{messageText}</ReactMarkdown>

            {/* Dummy text section for all AI responses */}
            <div className="mt-2 text-xs text-slate-600 dark:text-slate-400 italic">
              This analysis is based on advanced medical AI algorithms and
              should be verified by a healthcare professional.
            </div>

            {/* Prediction data section */}
            {hasPrediction && (
              <div className="mt-4 p-3 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-700">
                <div className="flex items-center gap-2 mb-2">
                  <Activity className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                  <h4 className="font-medium text-slate-800 dark:text-slate-200">
                    Diagnosis Prediction
                  </h4>
                </div>

                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-600 dark:text-slate-400">
                      Condition
                    </span>
                    <span className="font-medium text-slate-800 dark:text-slate-200">
                      {condition || "No specific condition"}
                    </span>
                  </div>

                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-600 dark:text-slate-400">
                      Confidence
                    </span>
                    <div className="flex items-center gap-2">
                      <div className="w-24 bg-slate-200 dark:bg-slate-700 rounded-full h-2">
                        <div
                          className="bg-gradient-to-r from-emerald-500 to-green-500 h-full rounded-full"
                          style={{ width: `${(confidence || 0) * 100}%` }}
                        />
                      </div>
                      <span className="font-medium text-slate-800 dark:text-slate-200">
                        {confidence
                          ? `${(confidence * 100).toFixed(1)}%`
                          : "N/A"}
                      </span>
                    </div>
                  </div>

                  <div className="flex items-start gap-2 mt-3 pt-3 border-t border-slate-200 dark:border-slate-700">
                    <AlertCircle className="w-4 h-4 text-amber-500 flex-shrink-0 mt-0.5" />
                    <span className="text-xs text-slate-600 dark:text-slate-400">
                      <strong>Disclaimer:</strong> This is an AI-generated
                      prediction for informational purposes only. Always consult
                      with qualified healthcare professionals for accurate
                      diagnosis and treatment.
                    </span>
                  </div>
                </div>
              </div>
            )}

            {/* Additional dummy information section */}
            {hasPrediction && (
              <div className="mt-3 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-200 dark:border-blue-800">
                <div className="flex items-center gap-2 mb-2">
                  <TrendingUp className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                  <h4 className="text-sm font-medium text-blue-800 dark:text-blue-300">
                    Related Information
                  </h4>
                </div>
                <ul className="text-xs text-blue-700 dark:text-blue-400 space-y-1">
                  <li>
                    • This prediction is based on pattern recognition algorithms
                  </li>
                  <li>• The confidence score indicates algorithm certainty</li>
                  <li>• Model trained on diverse medical datasets</li>
                  <li>• Regular accuracy validation performed</li>
                </ul>
              </div>
            )}
          </div>

          <div className="flex items-center justify-between mt-2">
            <span className="text-xs opacity-60">
              {formatTime(chat.createdAt)}
            </span>
            <button
              onClick={handleSpeak}
              className={`flex items-center justify-center w-6 h-6 rounded-full transition-colors ${
                isSpeaking
                  ? "bg-emerald-100 text-emerald-600 dark:bg-emerald-900 dark:text-emerald-300"
                  : "bg-slate-100 text-slate-500 hover:bg-slate-200 dark:bg-slate-700 dark:text-slate-400 dark:hover:bg-slate-600"
              }`}
              title={isSpeaking ? "Stop speaking" : "Speak message"}
            >
              <Volume2 className="w-3 h-3" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
