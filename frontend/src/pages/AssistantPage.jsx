import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import {
  MessageSquarePlus,
  Mic,
  MicOff,
  RotateCcw,
  Send,
  Square,
  Trash2,
  Volume2,
  VolumeX,
} from "lucide-react";
import AppShell from "../layouts/AppShell";
import AICompanionOrb from "../components/AICompanionOrb";
import ActionProposalCard from "../components/ActionProposalCard";
import AudioWaveform from "../components/AudioWaveform";
import RichMessageText from "../components/RichMessageText";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/apiClient";
import { useAssistantVoice } from "../utils/useAssistantVoice";

export default function AssistantPage() {
  const { user } = useAuth();
  const location = useLocation();
  const [conversations, setConversations] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [input, setInput] = useState("");
  const [thinking, setThinking] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);
  const [loadingConv, setLoadingConv] = useState(true);
  const [error, setError] = useState("");
  const endRef = useRef(null);
  const sendRef = useRef(null);

  const loadConversations = useCallback(async () => {
    try {
      const [cRes, sRes] = await Promise.all([
        apiRequest("/assistant/conversations"),
        apiRequest("/assistant/suggestions"),
      ]);
      setConversations(cRes.conversations || []);
      setSuggestions(sRes.suggestions || []);
    } catch (err) {
      setError(err.message || "Could not load assistant conversations.");
    } finally {
      setLoadingConv(false);
    }
  }, []);

  useEffect(() => {
    loadConversations();
  }, [loadConversations]);

  const openConversation = async (convId) => {
    setActiveId(convId);
    setError("");
    try {
      const res = await apiRequest(`/assistant/conversations/${convId}`);
      setMessages(res.messages || []);
    } catch (err) {
      setError(err.message || "Could not open conversation.");
    }
  };

  const handleNewChat = () => {
    setActiveId(null);
    setMessages([]);
    setError("");
  };

  const handleDeleteConversation = async (convId) => {
    setError("");
    try {
      await apiRequest(`/assistant/conversations/${convId}`, { method: "DELETE" });
      setConversations((prev) => prev.filter((c) => c.id !== convId));
      if (activeId === convId) {
        setActiveId(null);
        setMessages([]);
      }
    } catch (err) {
      setError(err.message || "Could not delete conversation.");
    }
  };

  const voice = useAssistantVoice({
    onFinalSpeech: (transcript) => {
      sendRef.current?.(transcript);
    },
  });

  const sendMessage = async (textOverride) => {
    const text = (textOverride ?? input).trim();
    if (!text || thinking) return;
    setError("");
    if (textOverride === undefined) setInput("");
    setThinking(true);
    try {
      const res = await apiRequest("/assistant/chat", {
        method: "POST",
        body: {
          conversation_id: activeId,
          message: text,
          current_page: location.pathname,
        },
      });
      const conv = res.conversation;
      setActiveId(conv.id);
      setConversations((prev) => {
        const rest = prev.filter((c) => c.id !== conv.id);
        return [conv, ...rest];
      });
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      if (res.assistant_message?.suggestions?.length) {
        setSuggestions(res.assistant_message.suggestions);
      }
      voice.speak(res.assistant_message?.text);
    } catch (err) {
      setError(err.message || "Could not send message.");
    } finally {
      setThinking(false);
    }
  };
  sendRef.current = sendMessage;

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleConfirm = async (nonce) => {
    setActionBusy(true);
    setError("");
    try {
      const res = await apiRequest("/assistant/actions/confirm", {
        method: "POST",
        body: { nonce },
      });
      setMessages((prev) =>
        prev
          .map((m) =>
            m.action_proposal?.nonce === nonce
              ? { ...m, action_proposal: { ...m.action_proposal, status: "executed" } }
              : m
          )
          .concat(res.assistant_message ? [res.assistant_message] : [])
      );
      if (res.assistant_message?.text) voice.speak(res.assistant_message.text);
    } catch (err) {
      setError(err.message || "Could not execute action.");
    } finally {
      setActionBusy(false);
    }
  };

  const handleCancel = async (nonce) => {
    setActionBusy(true);
    setError("");
    try {
      await apiRequest("/assistant/actions/cancel", {
        method: "POST",
        body: { nonce },
      });
      setMessages((prev) =>
        prev.map((m) =>
          m.action_proposal?.nonce === nonce
            ? { ...m, action_proposal: { ...m.action_proposal, status: "cancelled" } }
            : m
        )
      );
    } catch (err) {
      setError(err.message || "Could not cancel action.");
    } finally {
      setActionBusy(false);
    }
  };

  const orbState = voice.listening
    ? "listening"
    : thinking || voice.processing
    ? "thinking"
    : voice.speaking
    ? "speaking"
    : "idle";

  return (
    <AppShell title="SkillBridge AI">
      <div className="grid gap-4 lg:grid-cols-[270px_1fr]">
        {/* Conversation History Sidebar */}
        <aside className="flex flex-col rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-3.5">
          <button
            type="button"
            onClick={handleNewChat}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#06628E] px-3.5 py-2.5 text-sm font-medium text-white transition hover:bg-[#063B65]"
          >
            <MessageSquarePlus className="h-4 w-4" />
            New conversation
          </button>

          <div className="mt-4 text-xs font-semibold uppercase tracking-wide text-[var(--sb-text-muted)]">
            Saved conversations
          </div>
          <div className="mt-2 max-h-[340px] space-y-1.5 overflow-y-auto lg:max-h-[520px]">
            {loadingConv ? (
              <p className="text-xs text-[var(--sb-text-muted)]">Loading conversations...</p>
            ) : conversations.length === 0 ? (
              <p className="text-xs text-[var(--sb-text-muted)]">
                No saved conversations yet. Start by asking a question.
              </p>
            ) : (
              conversations.map((c) => (
                <div
                  key={c.id}
                  className={`group flex items-center justify-between gap-2 rounded-xl px-2.5 py-2 text-xs transition ${
                    activeId === c.id
                      ? "bg-[var(--sb-surface-subtle)] font-semibold text-[#087DB4]"
                      : "text-[var(--sb-text)] hover:bg-[var(--sb-surface-subtle)]"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => openConversation(c.id)}
                    className="min-w-0 flex-1 truncate text-left"
                  >
                    {c.title}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDeleteConversation(c.id)}
                    aria-label={`Delete conversation ${c.title}`}
                    className="rounded-lg p-1 text-[var(--sb-text-muted)] opacity-80 hover:text-rose-500"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </aside>

        {/* Main Chat Area */}
        <section className="flex min-h-[560px] flex-col rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)]">
          <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--sb-border)] px-5 py-3.5">
            <div className="flex items-center gap-3">
              <AICompanionOrb state={orbState} size="md" />
              <div>
                <h1 className="text-base font-bold text-[var(--sb-text)]">
                  SkillBridge AI Companion
                </h1>
                <p className="text-xs text-[var(--sb-text-muted)]">
                  {voice.listening
                    ? "Listening... speak naturally"
                    : voice.processing
                    ? "Preparing microphone..."
                    : thinking
                    ? "Understanding & checking your SkillBridge data..."
                    : voice.speaking
                    ? `Speaking${voice.activeVoiceName ? ` (${voice.activeVoiceName})` : ""}...`
                    : `Personalized for your ${user?.role?.replace("_", " ")} workspace`}
                </p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {voice.speaking && (
                <button
                  type="button"
                  onClick={voice.stopSpeaking}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-rose-500/15 px-3 py-1.5 text-xs font-medium text-rose-600 dark:text-rose-300"
                >
                  <Square className="h-3.5 w-3.5 fill-current" /> Stop speaking
                </button>
              )}
              {voice.devices.length > 1 && (
                <select
                  aria-label="Select microphone"
                  value={voice.selectedDeviceId}
                  onChange={(e) => voice.setSelectedDeviceId(e.target.value)}
                  className="max-w-[180px] rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-2.5 py-1.5 text-xs text-[var(--sb-text)]"
                >
                  <option value="">Default microphone</option>
                  {voice.devices.map((d, i) => (
                    <option key={d.deviceId} value={d.deviceId}>
                      {d.label || `Microphone ${i + 1}`}
                    </option>
                  ))}
                </select>
              )}
              {voice.availableVoices.length > 0 && (
                <select
                  aria-label="Select companion voice"
                  value={voice.selectedVoiceURI}
                  onChange={(e) => voice.setSelectedVoiceURI(e.target.value)}
                  className="max-w-[190px] rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-2.5 py-1.5 text-xs text-[var(--sb-text)]"
                >
                  <option value="">Auto ({voice.activeVoiceName || "Natural English"})</option>
                  {voice.availableVoices.map((v) => (
                    <option key={v.voiceURI} value={v.voiceURI}>
                      {v.name} ({v.lang})
                    </option>
                  ))}
                </select>
              )}
              {voice.ttsSupported && (
                <button
                  type="button"
                  onClick={() => {
                    if (voice.speaking) voice.stopSpeaking();
                    voice.setVoiceEnabled((v) => !v);
                  }}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface-subtle)] px-3 py-1.5 text-xs font-medium text-[var(--sb-text)]"
                >
                  {voice.voiceEnabled ? <Volume2 className="h-3.5 w-3.5" /> : <VolumeX className="h-3.5 w-3.5" />}
                  {voice.voiceEnabled ? "Voice replies on" : "Voice replies muted"}
                </button>
              )}
            </div>
          </header>

          <div className="flex-1 space-y-4 overflow-y-auto p-5 text-sm">
            {messages.length === 0 && (
              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface-subtle)] p-4 text-xs text-[var(--sb-text-muted)] sm:text-sm">
                <p className="font-semibold text-[var(--sb-text)]">
                  Ask anything in your own words, or choose a quick topic below.
                </p>
                <p className="mt-1">
                  I only use your authorized SkillBridge records and always ask for confirmation before saving jobs, updating progress, or changing statuses. Browser voice recognition uses your browser&apos;s speech service; no audio recordings are stored.
                </p>
              </div>
            )}

            {messages.map((m) => (
              <div
                key={m.id}
                className={`flex flex-col ${m.sender === "user" ? "items-end" : "items-start"}`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                    m.sender === "user"
                      ? "bg-[#06628E] text-white"
                      : "border border-[var(--sb-border)] bg-[var(--sb-surface-subtle)] text-[var(--sb-text)]"
                  }`}
                >
                  {m.sender === "user" ? m.text : <RichMessageText text={m.text} />}
                  <ActionProposalCard
                    proposal={m.action_proposal}
                    busy={actionBusy}
                    onConfirm={handleConfirm}
                    onCancel={handleCancel}
                  />
                  {m.sender === "assistant" && voice.ttsSupported && (
                    <div className="mt-2 flex justify-end">
                      <button
                        type="button"
                        onClick={() => voice.speak(m.text, true)}
                        aria-label="Replay response aloud"
                        className="inline-flex items-center gap-1 text-[11px] text-[var(--sb-text-muted)] hover:text-[#087DB4]"
                      >
                        <Volume2 className="h-3.5 w-3.5" /> Replay
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))}

            {suggestions.length > 0 && (
              <div className="flex flex-wrap gap-2 pt-2">
                {suggestions.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => sendMessage(s)}
                    className="rounded-full border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 py-1.5 text-xs font-medium text-[var(--sb-text)] transition hover:border-[#087DB4] hover:text-[#087DB4]"
                  >
                    {s}
                  </button>
                ))}
              </div>
            )}
            <div ref={endRef} />
          </div>

          {voice.listening && (
            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--sb-border)] bg-[var(--sb-surface-subtle)] px-5 py-2.5 text-xs">
              <div className="flex min-w-0 items-center gap-2.5">
                <AudioWaveform levels={voice.audioLevels} active={voice.listening} />
                <span className="truncate italic text-[var(--sb-text)]">
                  {voice.interimText ? `“${voice.interimText}”` : "Listening... speak naturally"}
                </span>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <button
                  type="button"
                  onClick={voice.finishListeningAndSubmit}
                  className="rounded-lg bg-[#06628E] px-2.5 py-1 font-medium text-white"
                >
                  Send now
                </button>
                <button
                  type="button"
                  onClick={voice.cancelListening}
                  className="rounded-lg border border-[var(--sb-border)] px-2.5 py-1 text-[var(--sb-text)]"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}

          {(error || voice.voiceNotice) && (
            <div className="flex items-center justify-between gap-2 border-t border-[var(--sb-border)] bg-[var(--sb-surface-subtle)] px-5 py-2 text-xs text-amber-700 dark:text-amber-300">
              <span>{error || voice.voiceNotice}</span>
              {voice.voiceNotice && !voice.listening && (
                <button
                  type="button"
                  onClick={voice.startListening}
                  className="inline-flex shrink-0 items-center gap-1 font-medium underline"
                >
                  <RotateCcw className="h-3.5 w-3.5" /> Retry mic
                </button>
              )}
            </div>
          )}

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="flex flex-wrap items-center gap-2 border-t border-[var(--sb-border)] p-3.5"
          >
            <button
              type="button"
              onClick={voice.listening ? voice.cancelListening : voice.startListening}
              aria-label={voice.listening ? "Cancel voice input" : "Start voice input"}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-2.5 text-xs font-medium transition ${
                voice.listening
                  ? "bg-rose-500 text-white"
                  : "border border-[var(--sb-border)] bg-[var(--sb-surface-subtle)] text-[var(--sb-text)] hover:border-[#087DB4]"
              }`}
            >
              {voice.listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
              <span className="hidden sm:inline">{voice.listening ? "Cancel" : "Voice"}</span>
            </button>
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask SkillBridge AI anything..."
              className="min-w-0 flex-1 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3.5 py-2.5 text-sm text-[var(--sb-text)] focus:border-[#087DB4] focus:outline-none"
            />
            <button
              type="submit"
              disabled={thinking || !input.trim()}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#06628E] px-4 py-2.5 text-sm font-medium text-white transition hover:bg-[#063B65] disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              Send
            </button>
          </form>
        </section>
      </div>
    </AppShell>
  );
}
