"use client";

import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "./sidebar";
import ChatHeader from "./ChatHeader";
import MessagesArea from "./MessagesArea";
import InputArea from "./InputArea";
import { Menu, Mic, PhoneCall, PhoneOff,Bot } from "lucide-react";
import {
  createSection,
  getSections,
  getSection,
  sendMessage,
  sendMessageOffline,
} from "@/services/chat/chatServices";
import { useToast } from "@/components/ui/ToastProvider";
import { useLanguage } from "@/contexts/LanguageContext";

export function ChatInterface({ isSidebarOpen, setIsSidebarOpen }) {
  const [sections, setSections] = useState([]);
  const [currentSection, setCurrentSection] = useState(null);
  const [chats, setChats] = useState([]);
  const [message, setMessage] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [editingSection, setEditingSection] = useState(null);
  const [editTitle, setEditTitle] = useState("");
  const [isLoadingSections, setIsLoadingSections] = useState(true);
  const [hoveredSection, setHoveredSection] = useState(null);
  const [isListening, setIsListening] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [includeWebSearch, setIncludeWebSearch] = useState(false);
  const [includeYouTube, setIncludeYouTube] = useState(false);
  const [includeEcgUpload, setIncludeEcgUpload] = useState(false);
  const [isOnline, setIsOnline] = useState(true);
  const [vapiReady, setVapiReady] = useState(false);
  const [isCalling, setIsCalling] = useState(false);
  const vapiRef = useRef(null);

  const messagesEndRef = useRef(null);
  const recognitionRef = useRef(null);
  const silenceTimeoutRef = useRef(null);
  const router = useRouter();

  const { showToast } = useToast();
  const { locale } = useLanguage();

  const LUNA_API_BASE =
    process.env.NEXT_PUBLIC_LUNA_API_URL || "http://localhost:5001";

  useEffect(() => {
    const init = async () => {
      await loadSections(); // Load all sections
      if (currentSection?._id) {
        await selectSection(currentSection); // Fetch chats for default section
      }
    };
    init();

    // Initialize speech recognition if available
    if ("SpeechRecognition" in window || "webkitSpeechRecognition" in window) {
      const SpeechRecognition =
        window.SpeechRecognition || window.webkitSpeechRecognition;
      recognitionRef.current = new SpeechRecognition();
      recognitionRef.current.continuous = true;
      recognitionRef.current.interimResults = true;
      recognitionRef.current.lang = "en-US";

      recognitionRef.current.onresult = (event) => {
        if (silenceTimeoutRef.current) clearTimeout(silenceTimeoutRef.current);

        const transcript = Array.from(event.results)
          .map((result) => result[0])
          .map((result) => result.transcript)
          .join("");
        setMessage(transcript);

        silenceTimeoutRef.current = setTimeout(() => {
          if (isListening) {
            recognitionRef.current.stop();
            setIsListening(false);
          }
        }, 3000);
      };

      recognitionRef.current.onend = () => {
        if (silenceTimeoutRef.current) clearTimeout(silenceTimeoutRef.current);
        if (isListening) {
          setTimeout(() => {
            try {
              recognitionRef.current.start();
            } catch (error) {
              console.error("Error restarting speech recognition:", error);
              setIsListening(false);
            }
          }, 100);
        }
      };

      recognitionRef.current.onerror = (event) => {
        console.error("Speech recognition error:", event.error);
        if (silenceTimeoutRef.current) clearTimeout(silenceTimeoutRef.current);
        setIsListening(false);
      };
    }

    return () => {
      if (recognitionRef.current) recognitionRef.current.stop();
      if (silenceTimeoutRef.current) clearTimeout(silenceTimeoutRef.current);
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    const publicKey = process.env.NEXT_PUBLIC_VAPI_PUBLIC_KEY;
    if (!publicKey || typeof window === "undefined") return;

    import("@vapi-ai/web")
      .then((mod) => {
        if (!mounted) return;
        const Vapi = mod?.default || mod;
        vapiRef.current = new Vapi(publicKey);
        setVapiReady(true);
        vapiRef.current.on?.("call-start", () => setIsCalling(true));
        vapiRef.current.on?.("call-end", () => setIsCalling(false));
        vapiRef.current.on?.("error", () => setIsCalling(false));
      })
      .catch((err) => {
        console.error("Failed to load Vapi SDK:", err);
      });

    return () => {
      mounted = false;
      try {
        vapiRef.current?.stop?.();
      } catch (_) {
        // ignore
      }
      vapiRef.current = null;
    };
  }, []);

  const toggleVapiCall = async () => {
    if (!vapiRef.current) return;
    const assistantId = process.env.NEXT_PUBLIC_VAPI_ASSISTANT_ID;
    if (!assistantId) {
      console.warn("Missing NEXT_PUBLIC_VAPI_ASSISTANT_ID");
      return;
    }
    try {
      if (isCalling) {
        await vapiRef.current.stop?.();
        return;
      }
      try {
        const assistantOverrides = {
          variableValues: { language: locale },
        };
        await vapiRef.current.start?.(assistantId, assistantOverrides);
      } catch (startError) {
        console.warn("Vapi start with language metadata failed, retrying:", startError);
        await vapiRef.current.start?.(assistantId);
      }
    } catch (err) {
      console.error("Vapi call failed:", err);
      setIsCalling(false);
    }
  };

  useEffect(() => {
    if (typeof window === "undefined") return;
    setIsOnline(navigator.onLine);
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => {
      setIsOnline(false);
      setIncludeWebSearch(false);
      setIncludeYouTube(false);
    };
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);
    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [chats]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  const loadSections = async () => {
    setIsLoadingSections(true);
    try {
      const response = await getSections();
      const list = response.data?.data || [];
      setSections(list);
      const hasCurrent =
        currentSection &&
        list.some((section) => section._id === currentSection._id);
      if (list.length > 0 && (!currentSection || !hasCurrent)) {
        await selectSection(list[0]);
      }
    } catch (error) {
      console.error("Error loading sections:", error);
    } finally {
      setIsLoadingSections(false);
    }
  };

  const onClickBack = async () => {
    router.push("/");
  };

  const createNewSection = async () => {
    try {
      const response = await createSection();
      const newSection = response.data;
      setSections((prev) => [newSection, ...prev]);
      setCurrentSection(newSection);
      setChats([]);
    } catch (error) {
      console.error("Error creating section:", error);
    }
  };

  const selectSection = async (section) => {
    try {
      setCurrentSection(section);
      const response = await getSection(section._id);
      setChats(response.data.data.chats);
    } catch (error) {
      console.error("Error loading section:", error);
    }
  };

  const handleSendMessage = async () => {
    if ((!message.trim() && selectedFiles.length === 0) || isLoading) return;

    let sectionToUse = currentSection;

    if (includeEcgUpload && selectedFiles.length === 0) {
      showToast("Please upload an ECG image before sending");
      return;
    }

    if (!currentSection) {
      try {
        const title = message.substring(0, 30) || "Files upload";
        const newSection = await createSection();
        sectionToUse = newSection.data;
        setCurrentSection(sectionToUse);
        setSections((prev) => [sectionToUse, ...prev]);
      } catch (error) {
        console.error("Error creating section:", error);
        return;
      }
    }

    const messageToSend = message;
    const userMessage = {
      _id: Date.now() + "-user",
      message: messageToSend,
      isUser: true,
      createdAt: new Date(),
      files: selectedFiles,
    };

    setChats((prev) => [...prev, userMessage]);
    setMessage("");
    setIsLoading(true);

    try {
      let imageBase64 = null;
      const shouldUseEcg =
        includeEcgUpload && selectedFiles && selectedFiles.length > 0;

      // Convert the first image file to base64
      if (selectedFiles.length > 0) {
        const file = selectedFiles[0];

        // Check if it's an image file
        if (file.type.startsWith("image/")) {
          imageBase64 = await new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => {
              // Get base64 string
              const base64 = reader.result;
              resolve(base64);
            };
            reader.onerror = reject;
            reader.readAsDataURL(file);
          });
        } else {
          if (shouldUseEcg) {
            showToast("Please upload an ECG image (PNG/JPG)");
            setIsLoading(false);
            return;
          }
        }
      }

      const messageFn = isOnline ? sendMessage : sendMessageOffline;
      const searchRes = await messageFn(sectionToUse._id, {
        text: messageToSend,
        image: imageBase64, // Pass base64 string
        language: locale,
      });

      if ((searchRes?.error || searchRes?.prediction?.error) && !searchRes?.reply) {
        const rawError =
          searchRes?.error ||
          searchRes?.prediction?.error ||
          "Failed to send message";
        const errorText =
          typeof rawError === "string" ? rawError : "Failed to send message";
        showToast(errorText);

        const aiMessageId = Date.now() + "-ai";
        const aiMessage = {
          _id: aiMessageId,
          message: errorText,
          reply: errorText,
          prediction: null,
          analysis: null,
          isUser: false,
          createdAt: new Date(),
          webSources: [],
          webSummary: "",
          youtubeVideos: [],
        };

        setChats((prev) => [...prev, aiMessage]);
        return;
      }

      console.log("API Response:", searchRes);

      const analysis = searchRes?.analysis || null;
      const fallbackPrediction =
        !searchRes?.prediction && analysis
          ? {
              class: analysis.condition,
              confidence: analysis.confidence,
              triage: analysis.triage,
              uncertainty: analysis.uncertainty,
              heatmap_url: analysis.heatmap_url,
              clinician_summary: analysis.clinician_summary,
              patient_summary: analysis.patient_summary,
              recommendations: analysis.recommendations,
              report_id: analysis.report_id,
              has_prediction: true,
            }
          : null;

      const aiMessageId = Date.now() + "-ai";
      const aiMessage = {
        _id: aiMessageId,
        message: searchRes?.reply || "",
        reply: searchRes?.reply || "",
        prediction: searchRes?.prediction || fallbackPrediction || null,
        analysis,
        isUser: false,
        createdAt: new Date(),
        webSources: [],
        webSummary: "",
        youtubeVideos: [],
      };

      setChats((prev) => [...prev, aiMessage]);

      if (isOnline && (includeWebSearch || includeYouTube)) {
        const predictedCondition =
          searchRes?.prediction?.class || analysis?.condition || "";
        const baseQuery =
          messageToSend?.trim() ||
          (predictedCondition ? `ECG ${predictedCondition}` : "ECG analysis");
        const searchQuery = predictedCondition
          ? `${baseQuery} ${predictedCondition} explanation`
          : baseQuery;

        const webSearchPromise = includeWebSearch
          ? fetch(`${LUNA_API_BASE}/api/chat`, {
              method: "POST",
              headers: {
                "Content-Type": "application/json",
              },
              body: JSON.stringify({
                prompt: searchQuery,
                options: {
                  includeSearch: true,
                  includeImageSearch: false,
                },
              }),
            })
          : null;

        const youtubePromise = includeYouTube
          ? fetch(`${LUNA_API_BASE}/api/youtube/youtube/search`, {
              method: "POST",
              headers: {
                "Content-Type": "application/json",
              },
              body: JSON.stringify({
                query: searchQuery,
                maxResults: 5,
                order: "relevance",
              }),
            })
          : null;

        const [webResult, youtubeResult] = await Promise.allSettled([
          webSearchPromise,
          youtubePromise,
        ]);

        let webSources = [];
        let webSummary = "";
        if (webResult?.status === "fulfilled" && webResult.value) {
          try {
            const webJson = await webResult.value.json();
            const rawSources = webJson?.sources || [];
            webSummary = webJson?.content || "";
            webSources = Array.isArray(rawSources)
              ? rawSources.map((source) => {
                  if (typeof source === "string") {
                    return { url: source, title: source };
                  }
                  return {
                    url: source.url || source.link || "",
                    title: source.title || source.name || source.url || "Source",
                  };
                })
              : [];
          } catch (error) {
            console.error("Failed to parse web search response:", error);
          }
        }

        let youtubeVideos = [];
        if (youtubeResult?.status === "fulfilled" && youtubeResult.value) {
          try {
            const youtubeJson = await youtubeResult.value.json();
            youtubeVideos = Array.isArray(youtubeJson?.results)
              ? youtubeJson.results
              : [];
          } catch (error) {
            console.error("Failed to parse YouTube response:", error);
          }
        }

        if (webSources.length > 0 || youtubeVideos.length > 0 || webSummary) {
          setChats((prev) =>
            prev.map((msg) =>
              msg._id === aiMessageId
                ? {
                    ...msg,
                    webSources,
                    webSummary,
                    youtubeVideos,
                  }
                : msg
            )
          );
        }
      }
    } catch (error) {
      console.error("Error sending message:", error);
      showToast("Failed to send message");
    } finally {
      setIsLoading(false);
      setSelectedFiles([]); // Clear selected files after sending
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const startEditing = (section, e) => {
    e.stopPropagation();
    setEditingSection(section._id);
    setEditTitle(section.title);
  };

  const saveTitle = async () => {
    if (!editTitle.trim()) return;
    try {
      setSections((prev) =>
        prev.map((s) =>
          s._id === editingSection ? { ...s, title: editTitle } : s,
        ),
      );
      setCurrentSection((prev) =>
        prev && prev._id === editingSection
          ? { ...prev, title: editTitle }
          : prev,
      );
    } catch (error) {
      console.error("Error updating title:", error);
    }
    setEditingSection(null);
    setEditTitle("");
  };

  const handleDeleteSection = async (sectionId, e) => {
    e.stopPropagation();
    try {
      setSections((prev) => prev.filter((s) => s._id !== sectionId));
      if (currentSection?._id === sectionId) {
        setCurrentSection(null);
        setChats([]);
      }
    } catch (error) {
      console.error("Error deleting section:", error);
    }
  };

  const toggleSpeechRecognition = () => {
    if (!recognitionRef.current) {
      alert("Speech recognition is not supported in your browser");
      return;
    }

    if (isListening) {
      // Manual stop - clear timeout and stop recognition
      if (silenceTimeoutRef.current) {
        clearTimeout(silenceTimeoutRef.current);
      }
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      // Start recognition
      try {
        recognitionRef.current.start();
        setIsListening(true);

        // Set initial timeout in case no speech is detected at all
        silenceTimeoutRef.current = setTimeout(() => {
          if (isListening) {
            recognitionRef.current.stop();
            setIsListening(false);
          }
        }, 3000);
      } catch (error) {
        console.error("Error starting speech recognition:", error);
      }
    }
  };

  const formatTime = (date = new Date()) => {
    const now = new Date();
    const messageDate = new Date(date);
    const diffInMinutes = Math.floor((now - messageDate) / (1000 * 60));

    if (diffInMinutes < 60) {
      return `${diffInMinutes}m ago`;
    } else if (diffInMinutes < 1440) {
      return `${Math.floor(diffInMinutes / 60)}h ago`;
    } else {
      return messageDate.toLocaleDateString();
    }
  };

  return (
    <div className="flex h-screen bg-gradient-to-b from-slate-50 to-white dark:from-slate-950 dark:to-slate-900">
      {/* Sidebar */}
      <Sidebar
        isSidebarOpen={isSidebarOpen}
        onClickBack={onClickBack}
        createNewSection={createNewSection}
        isLoadingSections={isLoadingSections}
        sections={sections}
        currentSection={currentSection}
        editingSection={editingSection}
        editTitle={editTitle}
        hoveredSection={hoveredSection}
        onSelectSection={selectSection}
        onStartEditing={startEditing}
        onSaveTitle={saveTitle}
        onDeleteSection={handleDeleteSection}
        setEditTitle={setEditTitle}
        setHoveredSection={setHoveredSection}
        formatTime={formatTime}
      />

      {/* Backdrop for mobile */}
      {isSidebarOpen && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 z-10 md:hidden"
          onClick={() => setIsSidebarOpen(false)}
        />
      )}

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Chat Header */}
        <ChatHeader
          currentSection={currentSection}
          isSidebarOpen={isSidebarOpen}
          setIsSidebarOpen={setIsSidebarOpen}
          isOnline={isOnline}
          vapiReady={vapiReady}
          isCalling={isCalling}
          onToggleCall={toggleVapiCall}
        />

        {/* Toggle sidebar button for desktop when sidebar is closed */}
        {!isSidebarOpen && (
          <div className="absolute top-4 left-4 z-10">
            <button
              onClick={() => setIsSidebarOpen(true)}
              className="p-2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors bg-white dark:bg-slate-800 rounded-lg shadow-sm border border-slate-200 dark:border-slate-700"
            >
              <Menu className="w-5 h-5" />
            </button>
          </div>
        )}

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto bg-[radial-gradient(60rem_60rem_at_50%_-10%,_rgba(16,185,129,0.08),_transparent_60%)] dark:bg-[radial-gradient(60rem_60rem_at_50%_-10%,_rgba(16,185,129,0.12),_transparent_60%)]">
          <MessagesArea
            chats={chats}
            isLoading={isLoading}
            formatTime={formatTime}
            setMessage={setMessage}
          />
          <div ref={messagesEndRef} />
        </div>

        {isCalling && (
          <div className="fixed inset-0 z-50 flex items-center justify-center">
            <div className="absolute inset-0 bg-slate-900/40 dark:bg-slate-950/50 backdrop-blur-sm" />
            <div className="relative mx-4 w-full max-w-md rounded-3xl border border-emerald-200/60 dark:border-emerald-900/60 bg-white/90 dark:bg-slate-900/90 shadow-2xl backdrop-blur-xl">
              <div className="p-6 text-center">
                <div className="mx-auto mb-4 h-20 w-20 rounded-full bg-gradient-to-br from-emerald-500 to-green-500 flex items-center justify-center shadow-lg shadow-emerald-500/30">
                  <Bot className="h-9 w-9 text-white" />
                </div>
                <div className="text-lg font-semibold text-slate-900 dark:text-slate-100">
                  AI Doctor Call Active
                </div>
                <div className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                  Speak naturally. I am listening.
                </div>

                <div className="mt-6 flex items-end justify-center gap-2">
                  {Array.from({ length: 7 }).map((_, idx) => (
                    <div
                      key={`voice-bar-${idx}`}
                      className="voice-bar w-2 rounded-full bg-emerald-500/80 dark:bg-emerald-400/80"
                      style={{ animationDelay: `${idx * 0.12}s` }}
                    />
                  ))}
                </div>

                <button
                  onClick={toggleVapiCall}
                  className="mt-6 inline-flex items-center gap-2 rounded-full bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700 transition-colors"
                >
                  <PhoneOff className="w-3.5 h-3.5" />
                  End Call
                </button>
              </div>
            </div>
            <style jsx>{`
              @keyframes voiceBar {
                0% {
                  height: 6px;
                  opacity: 0.5;
                }
                50% {
                  height: 24px;
                  opacity: 1;
                }
                100% {
                  height: 10px;
                  opacity: 0.6;
                }
              }
              .voice-bar {
                height: 10px;
                animation: voiceBar 1.1s ease-in-out infinite;
              }
            `}</style>
          </div>
        )}

        {/* Input Area */}
        <InputArea
          message={message}
          setMessage={setMessage}
          isLoading={isLoading}
          handleSendMessage={handleSendMessage}
          handleKeyDown={handleKeyDown}
          isListening={isListening}
          toggleSpeechRecognition={toggleSpeechRecognition}
          selectedFiles={selectedFiles}
          setSelectedFiles={setSelectedFiles}
          includeWebSearch={includeWebSearch}
          setIncludeWebSearch={setIncludeWebSearch}
          includeYouTube={includeYouTube}
          setIncludeYouTube={setIncludeYouTube}
          includeEcgUpload={includeEcgUpload}
          setIncludeEcgUpload={setIncludeEcgUpload}
          isOnline={isOnline}
        />
      </div>
    </div>
  );
}
