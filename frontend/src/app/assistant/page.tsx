"use client";

import { useEffect, useState } from "react";
import { Mic, MicOff, Send, Volume2, VolumeX } from "lucide-react";
import { MobileShell } from "@/components/MobileShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

interface Citation {
  title: string;
  organization: string;
  original_url?: string;
}

interface ChatMessage {
  id: string;
  role: string;
  content: string;
  detected_language: string | null;
  intent: string | null;
  citations: Citation[];
}

interface VoiceStatus {
  bhashini_configured: boolean;
  active_provider: string;
  message: string;
}

interface ConversationItem {
  id: string;
  title: string;
  language: string;
  created_at: string;
}

export default function AssistantPage() {
  const { lang, t } = useApp();
  const [conversations, setConversations] = useState<ConversationItem[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [listening, setListening] = useState(false);
  const [speakingMessageId, setSpeakingMessageId] = useState<string | null>(null);
  const [voiceStatus, setVoiceStatus] = useState<VoiceStatus | null>(null);

  function refreshConversations() {
    apiFetch<ConversationItem[]>("/api/v1/assistant/conversations")
      .then(setConversations)
      .catch(() => undefined);
  }

  useEffect(() => {
    apiFetch<VoiceStatus>("/api/v1/language/voice-status").then(setVoiceStatus).catch(() => undefined);
    refreshConversations();
    return () => {
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  function stopSpeaking() {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setSpeakingMessageId(null);
  }

  async function selectConversation(id: string) {
    stopSpeaking();
    if (!id) {
      setConversationId(null);
      setMessages([]);
      return;
    }
    setConversationId(id);
    try {
      const msgs = await apiFetch<ChatMessage[]>(`/api/v1/assistant/conversations/${id}/messages`);
      setMessages(msgs);
    } catch {
      setMessages([]);
    }
  }

  function startNewConversation() {
    stopSpeaking();
    setConversationId(null);
    setMessages([]);
    setInput("");
  }

  function startVoiceInput() {
    const SpeechRec =
      (window as unknown as { SpeechRecognition?: new () => unknown; webkitSpeechRecognition?: new () => unknown })
        .SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: new () => unknown }).webkitSpeechRecognition;

    if (!SpeechRec) {
      alert("Browser speech recognition is unavailable on this device. Please type your question.");
      return;
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const recognition: any = new SpeechRec();
    recognition.lang = lang === "hi" ? "hi-IN" : lang === "mr" ? "mr-IN" : "en-IN";
    recognition.interimResults = false;
    setListening(true);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    recognition.onresult = (event: any) => {
      const transcript = event.results?.[0]?.[0]?.transcript || "";
      setInput((prev) => (prev ? `${prev} ${transcript}` : transcript));
    };
    recognition.onerror = () => setListening(false);
    recognition.onend = () => setListening(false);
    recognition.start();
  }

  function speakText(messageId: string, text: string) {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    if (speakingMessageId === messageId) {
      stopSpeaking();
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = lang === "hi" ? "hi-IN" : lang === "mr" ? "mr-IN" : "en-IN";
    utter.onend = () => setSpeakingMessageId((cur) => (cur === messageId ? null : cur));
    utter.onerror = () => setSpeakingMessageId((cur) => (cur === messageId ? null : cur));
    setSpeakingMessageId(messageId);
    window.speechSynthesis.speak(utter);
  }

  async function handleSend(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim() || sending) return;
    const text = input.trim();
    const tempId = `temp-${Date.now()}`;
    const optimisticMsg: ChatMessage = {
      id: tempId,
      role: "user",
      content: text,
      detected_language: lang,
      intent: null,
      citations: [],
    };
    setInput("");
    setMessages((prev) => [...prev, optimisticMsg]);
    setSending(true);
    try {
      const res = await apiFetch<{
        conversation_id: string;
        user_message: ChatMessage;
        assistant_message: ChatMessage;
      }>("/api/v1/assistant/chat", {
        method: "POST",
        body: JSON.stringify({
          conversation_id: conversationId,
          message: text,
          preferred_language: lang,
        }),
      });
      setConversationId(res.conversation_id);
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== tempId),
        res.user_message,
        res.assistant_message,
      ]);
      refreshConversations();
    } catch {
      setMessages((prev) => prev.filter((m) => m.id !== tempId));
      setInput(text);
    } finally {
      setSending(false);
    }
  }

  return (
    <MobileShell title={t("assistant", "GramSetu Saathi")} subtitle="">
      <div className="space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={startNewConversation}
            className="min-h-[40px] px-3.5 py-2 rounded-lg bg-[#14452B] text-[#F9F7F1] text-xs font-extrabold shrink-0"
          >
            {t("new_conversation", "+ New Chat")}
          </button>

          {conversations.length > 0 && (
            <select
              aria-label={t("previous_conversations", "Previous Conversations")}
              value={conversationId || ""}
              onChange={(e) => selectConversation(e.target.value)}
              className="flex-1 min-w-[180px] min-h-[40px] px-3 py-2 rounded-lg border border-[#D4CEC0] bg-white text-xs font-bold text-[#18211B]"
            >
              <option value="">
                {t("previous_conversations", "Previous Conversations")} ({conversations.length})
              </option>
              {conversations.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title}
                </option>
              ))}
            </select>
          )}
        </div>

        {voiceStatus && (
          <div className="text-xs font-semibold bg-[#EFECE3] border border-[#D4CEC0] rounded-lg px-3.5 py-2 text-[#18211B]">
            Voice Mode: <span className="font-extrabold">{voiceStatus.active_provider.replace(/_/g, " ")}</span> — {voiceStatus.message}
          </div>
        )}

        <div className="space-y-3 min-h-[45vh]">
          {messages.length === 0 && (
            <div className="bg-white rounded-xl border-2 border-[#D4CEC0] p-5 text-sm text-[#46544B] max-w-[68ch]">
              {t(
                "saathi_empty",
                "Ask in Hindi, Marathi, or English about government schemes (PM-KISAN, PMFBY) or crop advisories (wheat rust, rice blast)."
              )}
            </div>
          )}

          {messages.map((m) => (
            <div
              key={m.id}
              className={`rounded-xl p-4 text-sm space-y-2 max-w-[68ch] ${
                m.role === "user"
                  ? "bg-[#14452B] text-[#F9F7F1] ml-8"
                  : "bg-white border-2 border-[#D4CEC0] text-[#18211B] mr-4"
              }`}
            >
              <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>
              {m.role === "assistant" && (
                <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => speakText(m.id, m.content)}
                    className={`inline-flex items-center gap-1.5 text-xs font-extrabold ${
                      speakingMessageId === m.id ? "text-red-700" : "text-[#14452B]"
                    }`}
                  >
                    {speakingMessageId === m.id ? (
                      <>
                        <VolumeX className="w-4 h-4" />
                        <span>{t("stop_listening", "Stop")}</span>
                      </>
                    ) : (
                      <>
                        <Volume2 className="w-4 h-4" />
                        <span>{t("listen", "Listen")}</span>
                      </>
                    )}
                  </button>
                  {m.intent && <span className="text-[11px] font-semibold text-[#46544B]">Intent: {m.intent}</span>}
                </div>
              )}
              {m.citations?.length > 0 && (
                <div className="pt-2 border-t border-[#EFECE3] text-xs space-y-1 text-[#46544B]">
                  <div className="font-extrabold text-[#18211B]">{t("verified_sources", "Verified Sources:")}</div>
                  {m.citations.map((c, idx) => (
                    <div key={idx}>
                      • {c.organization} — {c.title}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}

          {sending && (
            <div className="bg-white border-2 border-[#D4CEC0] text-[#46544B] rounded-xl p-4 text-sm max-w-[68ch] mr-4 animate-pulse">
              {t("saathi_thinking", "GramSetu Saathi is thinking...")}
            </div>
          )}
        </div>

        <form onSubmit={handleSend} className="bg-white rounded-xl border-2 border-[#14452B] p-2 flex items-center gap-2">
          <button
            type="button"
            onClick={startVoiceInput}
            className={`h-11 w-11 rounded-lg flex items-center justify-center shrink-0 ${
              listening ? "bg-red-600 text-white" : "bg-[#D97706] text-[#18211B]"
            }`}
            title="Voice Input"
            aria-label="Voice Input"
          >
            {listening ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
          </button>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={t("ask_saathi_placeholder", "Ask GramSetu Saathi...")}
            className="flex-1 bg-transparent px-2 py-2 text-sm outline-none"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="h-11 w-11 rounded-lg bg-[#14452B] text-[#F9F7F1] flex items-center justify-center shrink-0 disabled:opacity-50"
            title="Send"
            aria-label="Send"
          >
            <Send className="w-5 h-5" />
          </button>
        </form>
      </div>
    </MobileShell>
  );
}
