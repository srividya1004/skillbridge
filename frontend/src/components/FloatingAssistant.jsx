import { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  Maximize2,
  Mic,
  MicOff,
  RotateCcw,
  Send,
  Square,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
import AICompanionOrb from "./AICompanionOrb";
import ActionProposalCard from "./ActionProposalCard";
import AudioWaveform from "./AudioWaveform";
import RichMessageText from "./RichMessageText";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/apiClient";
import { useAssistantVoice } from "../utils/useAssistantVoice";

export default function FloatingAssistant() {
  const { user } = useAuth();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [conversationId, setConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [input, setInput] = useState("");
  const [thinking, setThinking] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);
  const [error, setError] = useState("");
  const endRef = useRef(null);
  const sendRef = useRef(null);

  const rolePrefix =
    user?.role === "recruiter"
      ? "/recruiter"
      : user?.role === "admin"
      ? "/admin"
      : "/seeker";
  const fullPagePath = `${rolePrefix}/assistant`;
  const onFullPage = location.pathname === fullPagePath;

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
          conversation_id: conversationId,
          message: text,
          current_page: location.pathname,
        },
      });
      setConversationId(res.conversation.id);
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      if (res.assistant_message?.suggestions?.length) {
        setSuggestions(res.assistant_message.suggestions);
      }
      voice.speak(res.assistant_message?.text);
    } catch (err) {
      setError(err.message || "Could not reach SkillBridge AI.");
    } finally {
      setThinking(false);
    }
  };
  sendRef.current = sendMessage;

  useEffect(() => {
    if (!open || suggestions.length > 0 || !user) return;
    apiRequest("/assistant/suggestions")
      .then((res) => setSuggestions(res.suggestions || []))
      .catch(() => {});
  }, [open, suggestions.length, user]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, open]);

  if (!user || onFullPage) return null;

  const orbState = voice.listening
    ? "listening"
    : thinking || voice.processing
    ? "thinking"
    : voice.speaking
    ? "speaking"
    : "idle";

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
      setError(err.message || "Could not complete action.");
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

  return (
    <div className="fixed bottom-4 right-4 z-40 sm:bottom-6 sm:right-6">
      {open ? (
        <section
          aria-label="SkillBridge AI Assistant"
          className="sb-glass sb-chat-reveal flex max-h-[78vh] w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] shadow-2xl sm:w-[400px]"
        >
          <header className="flex items-center justify-between border-b border-[var(--sb-border)] px-3.5 py-2.5">
            <div className="flex items-center gap-2.5">
              <AICompanionOrb state={orbState} size="sm" />
              <div>
                <h2 className="text-sm font-semibold text-[var(--sb-text)]">
                  SkillBridge AI
                </h2>
                <p className="text-[11px] text-[var(--sb-text-muted)]">
                  {voice.listening
                    ? "Listening... speak naturally"
                    : voice.processing
                    ? "Preparing microphone..."
                    : thinking
                    ? "Understanding & checking data..."
                    : voice.speaking
                    ? "Speaking..."
                    : "Ready to help"}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              {voice.speaking && (
                <button
                  type="button"
                  onClick={voice.stopSpeaking}
                  aria-label="Stop speaking"
                  className="inline-flex items-center gap-1 rounded-lg bg-rose-500/15 px-2 py-1 text-[11px] font-medium text-rose-600 dark:text-rose-300"
                >
                  <Square className="h-3 w-3 fill-current" /> Stop
                </button>
              )}
              {voice.ttsSupported && (
                <button
                  type="button"
                  onClick={() => {
                    if (voice.speaking) voice.stopSpeaking();
                    voice.setVoiceEnabled((v) => !v);
                  }}
                  aria-label={voice.voiceEnabled ? "Mute voice replies" : "Enable voice replies"}
                  className="rounded-lg p-1.5 text-[var(--sb-text-muted)] hover:bg-[var(--sb-surface-subtle)]"
                >
                  {voice.voiceEnabled ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
                </button>
              )}
              <Link
                to={fullPagePath}
                onClick={() => setOpen(false)}
                aria-label="Open full assistant page"
                className="rounded-lg p-1.5 text-[var(--sb-text-muted)] hover:bg-[var(--sb-surface-subtle)]"
              >
                <Maximize2 className="h-4 w-4" />
              </Link>
              <button
                type="button"
                onClick={() => {
                  voice.cancelListening();
                  voice.stopSpeaking();
                  setOpen(false);
                }}
                aria-label="Close assistant"
                className="rounded-lg p-1.5 text-[var(--sb-text-muted)] hover:bg-[var(--sb-surface-subtle)]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </header>

          <div className="flex-1 space-y-3 overflow-y-auto px-3.5 py-3 text-xs">
            {messages.length === 0 && (
              <div className="rounded-xl bg-[var(--sb-surface-subtle)] p-3 text-[var(--sb-text-muted)]">
                Ask me anything in your own words about your SkillBridge profile, ATS results, jobs, or how to use this page.
              </div>
            )}

            {messages.map((m) => (
              <div
                key={m.id}
                className={`flex flex-col ${m.sender === "user" ? "items-end" : "items-start"}`}
              >
                <div
                  className={`max-w-[88%] rounded-2xl px-3 py-2 leading-relaxed ${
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
                    <div className="mt-1.5 flex justify-end">
                      <button
                        type="button"
                        onClick={() => voice.speak(m.text, true)}
                        aria-label="Replay response aloud"
                        className="inline-flex items-center gap-1 text-[10px] text-[var(--sb-text-muted)] hover:text-[#087DB4]"
                      >
                        <Volume2 className="h-3 w-3" /> Replay
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))}

            {suggestions.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pt-1">
                {suggestions.slice(0, 3).map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => sendMessage(s)}
                    className="rounded-full border border-[var(--sb-border)] bg-[var(--sb-surface)] px-2.5 py-1 text-[11px] text-[var(--sb-text)] transition hover:border-[#087DB4] hover:text-[#087DB4]"
                  >
                    {s}
                  </button>
                ))}
              </div>
            )}
            <div ref={endRef} />
          </div>

          {voice.listening && (
            <div className="flex items-center justify-between gap-2 border-t border-[var(--sb-border)] bg-[var(--sb-surface-subtle)] px-3.5 py-2 text-[11px]">
              <div className="flex min-w-0 items-center gap-2">
                <AudioWaveform levels={voice.audioLevels} active={voice.listening} />
                <span className="truncate italic text-[var(--sb-text)]">
                  {voice.interimText ? `“${voice.interimText}”` : "Listening..."}
                </span>
              </div>
              <div className="flex shrink-0 items-center gap-1.5">
                <button
                  type="button"
                  onClick={voice.finishListeningAndSubmit}
                  className="rounded-lg bg-[#06628E] px-2 py-1 font-medium text-white"
                >
                  Send
                </button>
                <button
                  type="button"
                  onClick={voice.cancelListening}
                  className="rounded-lg border border-[var(--sb-border)] px-2 py-1 text-[var(--sb-text)]"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}

          {(error || voice.voiceNotice) && (
            <div className="flex items-center justify-between gap-2 border-t border-[var(--sb-border)] bg-[var(--sb-surface-subtle)] px-3.5 py-1.5 text-[11px] text-amber-700 dark:text-amber-300">
              <span>{error || voice.voiceNotice}</span>
              {voice.voiceNotice && !voice.listening && (
                <button
                  type="button"
                  onClick={voice.startListening}
                  className="inline-flex shrink-0 items-center gap-1 font-medium underline"
                >
                  <RotateCcw className="h-3 w-3" /> Retry
                </button>
              )}
            </div>
          )}

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="flex items-center gap-1.5 border-t border-[var(--sb-border)] p-2.5"
          >
            <button
              type="button"
              onClick={voice.listening ? voice.cancelListening : voice.startListening}
              aria-label={voice.listening ? "Cancel voice input" : "Start voice input"}
              className={`rounded-xl p-2 transition ${
                voice.listening
                  ? "bg-rose-500 text-white"
                  : "bg-[var(--sb-surface-subtle)] text-[var(--sb-text-muted)] hover:text-[var(--sb-text)]"
              }`}
            >
              {voice.listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
            </button>
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask SkillBridge AI..."
              className="min-w-0 flex-1 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 py-2 text-xs text-[var(--sb-text)] focus:border-[#087DB4] focus:outline-none"
            />
            <button
              type="submit"
              disabled={thinking || !input.trim()}
              aria-label="Send message"
              className="rounded-xl bg-[#06628E] p-2 text-white transition hover:bg-[#063B65] disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </section>
      ) : (
        <button
          type="button"
          onClick={() => setOpen(true)}
          aria-label="Open SkillBridge AI Assistant"
          className="sb-glass group flex items-center gap-2.5 rounded-full border border-[var(--sb-border)] bg-[var(--sb-surface)] py-2 pl-2.5 pr-4 shadow-lg transition hover:-translate-y-0.5 hover:border-[#087DB4]"
        >
          <AICompanionOrb state="idle" size="sm" />
          <span className="text-xs font-semibold text-[var(--sb-text)]">
            Ask AI
          </span>
        </button>
      )}
    </div>
  );
}
