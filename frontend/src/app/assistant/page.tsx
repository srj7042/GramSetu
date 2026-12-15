"use client";

import { useEffect, useState } from "react";
import { Mic, MicOff, Send, Volume2 } from "lucide-react";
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

export default function AssistantPage() {
  const { lang } = useApp();
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [listening, setListening] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState<VoiceStatus | null>(null);

  useEffect(() => {
    apiFetch<VoiceStatus>("/api/v1/language/voice-status").then(setVoiceStatus).catch(() => undefined);
    apiFetch<{ id: string }[]>("/api/v1/assistant/conversations")
      .then((convs) => {
        if (convs.length > 0) {
          setConversationId(convs[0].id);
          return apiFetch<ChatMessage[]>(`/api/v1/assistant/conversations/${convs[0].id}/messages`);
        }
        return [];
      })
      .then((msgs) => {
        if (msgs) setMessages(msgs);
      })
      .catch(() => undefined);
  }, []);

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

  function speakText(text: string) {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = lang === "hi" ? "hi-IN" : lang === "mr" ? "mr-IN" : "en-IN";
    window.speechSynthesis.speak(utter);
  }

  async function handleSend(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim() || sending) return;
    const text = input.trim();
    setInput("");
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
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
    } finally {
      setSending(false);
    }
  }

  return (
    <MobileShell title="GramSetu Saathi">
      <div className="space-y-4">
        {voiceStatus && (
          <div className="text-xs bg-white border border-[#E0DDD2] rounded-xl px-3.5 py-2 text-[#526056]">
            Voice Mode: <strong>{voiceStatus.active_provider.replace(/_/g, " ")}</strong> — {voiceStatus.message}
          </div>
        )}

        <div className="space-y-3 min-h-[45vh]">
          {messages.length === 0 && (
            <div className="bg-white rounded-2xl border border-[#E0DDD2] p-5 text-sm text-[#526056]">
              Ask in Hindi, Marathi, or English about government schemes (PM-KISAN, PMFBY) or crop advisories (wheat rust, rice blast).
            </div>
          )}

          {messages.map((m) => (
            <div
              key={m.id}
              className={`rounded-2xl p-4 text-sm space-y-2 ${
                m.role === "user"
                  ? "bg-[#1F5E3B] text-white ml-8"
                  : "bg-white border border-[#E0DDD2] text-[#1C241E] mr-4"
              }`}
            >
              <div className="whitespace-pre-wrap">{m.content}</div>
              {m.role === "assistant" && (
                <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => speakText(m.content)}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-[#1F5E3B]"
                  >
                    <Volume2 className="w-3.5 h-3.5" />
                    <span>Listen</span>
                  </button>
                  {m.intent && <span className="text-[11px] text-[#526056]">Intent: {m.intent}</span>}
                </div>
              )}
              {m.citations?.length > 0 && (
                <div className="pt-2 border-t border-[#E0DDD2] text-xs space-y-1 text-[#526056]">
                  <div className="font-semibold">Sources:</div>
                  {m.citations.map((c, idx) => (
                    <div key={idx}>
                      • {c.organization} — {c.title}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>

        <form onSubmit={handleSend} className="bg-white rounded-2xl border border-[#E0DDD2] p-2.5 flex items-center gap-2">
          <button
            type="button"
            onClick={startVoiceInput}
            className={`p-3 rounded-xl shrink-0 ${
              listening ? "bg-red-600 text-white" : "bg-[#E6F2EB] text-[#1F5E3B]"
            }`}
            title="Voice Input"
          >
            {listening ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
          </button>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask GramSetu Saathi..."
            className="flex-1 bg-transparent px-2 py-2 text-sm outline-none"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="p-3 rounded-xl bg-[#1F5E3B] text-white shrink-0 disabled:opacity-50"
            title="Send"
          >
            <Send className="w-5 h-5" />
          </button>
        </form>
      </div>
    </MobileShell>
  );
}
