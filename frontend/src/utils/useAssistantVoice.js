import { useCallback, useEffect, useRef, useState } from "react";

const PREFERRED_ANGELIC_NAMES = [
  "ana",
  "aria",
  "jenny",
  "sonia",
  "neerja",
  "ava",
  "emma",
  "samantha",
  "zira",
  "libby",
  "clara",
  "google uk english female",
  "google us english",
];

function scoreEnglishVoice(v) {
  let s = 0;
  const name = (v.name || "").toLowerCase();
  const lang = (v.lang || "").toLowerCase();
  if (name.includes("ana")) s += 35;
  if (name.includes("natural") || name.includes("neural")) s += 45;
  if (name.includes("online")) s += 15;
  if (name.includes("google")) s += 25;
  if (PREFERRED_ANGELIC_NAMES.some((p) => name.includes(p))) s += 30;
  if (lang === "en-in") s += 14;
  else if (lang === "en-gb") s += 12;
  else if (lang === "en-us") s += 10;
  return s;
}

function pickBestEnglishVoice(voices, preferredURI = "") {
  if (!voices || voices.length === 0) return null;
  const enVoices = voices.filter((v) => /^en([-_]|$)/i.test(v.lang || ""));
  if (enVoices.length === 0) return null;
  if (preferredURI) {
    const exact = enVoices.find((v) => v.voiceURI === preferredURI);
    if (exact) return exact;
  }
  return [...enVoices].sort((a, b) => scoreEnglishVoice(b) - scoreEnglishVoice(a))[0];
}

function readStoredBool(key, fallback) {
  try {
    const val = localStorage.getItem(key);
    if (val === "true") return true;
    if (val === "false") return false;
  } catch {
    // ignore storage errors
  }
  return fallback;
}

function readStoredStr(key, fallback = "") {
  try {
    return localStorage.getItem(key) || fallback;
  } catch {
    return fallback;
  }
}

export function useAssistantVoice({ onFinalSpeech }) {
  const Recognition =
    typeof window !== "undefined"
      ? window.SpeechRecognition || window.webkitSpeechRecognition
      : null;
  const speechSupported = Boolean(Recognition);
  const ttsSupported =
    typeof window !== "undefined" && "speechSynthesis" in window;

  const [listening, setListening] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [voiceEnabled, setVoiceEnabledState] = useState(() =>
    ttsSupported ? readStoredBool("sb_voice_enabled", true) : false
  );
  const [voiceNotice, setVoiceNotice] = useState("");
  const [interimText, setInterimText] = useState("");
  const [devices, setDevices] = useState([]);
  const [selectedDeviceId, setSelectedDeviceIdState] = useState(() =>
    readStoredStr("sb_mic_device_id", "")
  );
  const [availableVoices, setAvailableVoices] = useState([]);
  const [selectedVoiceURI, setSelectedVoiceURIState] = useState(() =>
    readStoredStr("sb_voice_uri", "")
  );
  const [audioLevels, setAudioLevels] = useState(Array(12).fill(0.18));
  const [activeVoiceName, setActiveVoiceName] = useState("");

  const recRef = useRef(null);
  const waveIntervalRef = useRef(null);
  const speechEnergyRef = useRef(0.25);
  const silenceTimerRef = useRef(null);
  const finalBufferRef = useRef("");
  const speakingRef = useRef(false);
  const voiceRef = useRef(null);

  const setVoiceEnabled = useCallback((updater) => {
    setVoiceEnabledState((prev) => {
      const next = typeof updater === "function" ? updater(prev) : Boolean(updater);
      try {
        localStorage.setItem("sb_voice_enabled", String(next));
      } catch {
        // ignore
      }
      return next;
    });
  }, []);

  const setSelectedDeviceId = useCallback((devId) => {
    setSelectedDeviceIdState(devId);
    try {
      localStorage.setItem("sb_mic_device_id", devId || "");
    } catch {
      // ignore
    }
  }, []);

  const setSelectedVoiceURI = useCallback((uri) => {
    setSelectedVoiceURIState(uri);
    try {
      localStorage.setItem("sb_voice_uri", uri || "");
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    speakingRef.current = speaking;
  }, [speaking]);

  useEffect(() => {
    if (!ttsSupported) return undefined;
    const updateVoices = () => {
      const list = window.speechSynthesis.getVoices() || [];
      const enList = list
        .filter((v) => /^en([-_]|$)/i.test(v.lang || ""))
        .sort((a, b) => scoreEnglishVoice(b) - scoreEnglishVoice(a));
      setAvailableVoices(enList);
      const best = pickBestEnglishVoice(list, selectedVoiceURI);
      if (best) {
        voiceRef.current = best;
        setActiveVoiceName(best.name);
      }
    };
    updateVoices();
    window.speechSynthesis.addEventListener?.("voiceschanged", updateVoices);
    return () => {
      window.speechSynthesis.removeEventListener?.("voiceschanged", updateVoices);
    };
  }, [selectedVoiceURI, ttsSupported]);

  const stopWaveform = useCallback(() => {
    if (waveIntervalRef.current) {
      clearInterval(waveIntervalRef.current);
      waveIntervalRef.current = null;
    }
    speechEnergyRef.current = 0.2;
    setAudioLevels(Array(12).fill(0.18));
  }, []);

  const startWaveform = useCallback(() => {
    stopWaveform();
    let phase = 0;
    waveIntervalRef.current = setInterval(() => {
      phase += 0.45;
      speechEnergyRef.current = Math.max(0.25, speechEnergyRef.current * 0.88);
      const energy = speechEnergyRef.current;
      const bars = Array.from({ length: 12 }, (_, i) => {
        const wave = 0.5 + 0.5 * Math.sin(phase + i * 0.65);
        return Math.max(0.18, Math.min(1, energy * (0.45 + 0.55 * wave)));
      });
      setAudioLevels(bars);
    }, 80);
  }, [stopWaveform]);

  const clearSilenceTimer = useCallback(() => {
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => {
      clearSilenceTimer();
      stopWaveform();
      try {
        recRef.current?.abort();
      } catch {
        // ignore
      }
      if (ttsSupported) {
        try {
          window.speechSynthesis.cancel();
        } catch {
          // ignore
        }
      }
    };
  }, [clearSilenceTimer, stopWaveform, ttsSupported]);

  const refreshDevices = useCallback(async () => {
    if (!navigator?.mediaDevices?.enumerateDevices) return;
    try {
      const all = await navigator.mediaDevices.enumerateDevices();
      setDevices(all.filter((d) => d.kind === "audioinput"));
    } catch {
      // ignore
    }
  }, []);

  const stopSpeaking = useCallback(() => {
    if (!ttsSupported) return;
    try {
      window.speechSynthesis.cancel();
    } catch {
      // ignore
    }
    speakingRef.current = false;
    setSpeaking(false);
  }, [ttsSupported]);

  const finishListeningAndSubmit = useCallback(() => {
    clearSilenceTimer();
    stopWaveform();
    try {
      recRef.current?.stop();
    } catch {
      // ignore
    }
    setListening(false);
    setProcessing(false);
    const captured = finalBufferRef.current.trim();
    finalBufferRef.current = "";
    setInterimText("");
    if (captured && onFinalSpeech) {
      onFinalSpeech(captured);
    }
  }, [clearSilenceTimer, onFinalSpeech, stopWaveform]);

  const cancelListening = useCallback(() => {
    clearSilenceTimer();
    stopWaveform();
    finalBufferRef.current = "";
    try {
      recRef.current?.abort();
    } catch {
      // ignore
    }
    setListening(false);
    setProcessing(false);
    setInterimText("");
    setVoiceNotice("");
  }, [clearSilenceTimer, stopWaveform]);

  const startListening = useCallback(async () => {
    if (!Recognition) {
      setVoiceNotice("Voice input is not supported in this browser. Please type your message below.");
      return;
    }

    stopSpeaking();
    clearSilenceTimer();
    stopWaveform();
    finalBufferRef.current = "";
    try {
      recRef.current?.abort();
    } catch {
      // ignore
    }
    setVoiceNotice("");
    setInterimText("");
    setProcessing(true);

    if (navigator?.mediaDevices?.getUserMedia) {
      try {
        const audioConstraint = selectedDeviceId
          ? { deviceId: { exact: selectedDeviceId }, echoCancellation: true, noiseSuppression: true }
          : { echoCancellation: true, noiseSuppression: true };
        const stream = await navigator.mediaDevices.getUserMedia({ audio: audioConstraint });
        stream.getTracks().forEach((t) => t.stop());
        await refreshDevices();
      } catch (err) {
        setProcessing(false);
        const name = err?.name || "";
        if (name === "NotAllowedError" || name === "PermissionDeniedError") {
          setVoiceNotice("Microphone permission was denied. Allow mic access in browser settings or type below.");
        } else if (name === "NotFoundError" || name === "DevicesNotFoundError") {
          setVoiceNotice("No microphone was detected on this device. Please type your message below.");
        } else {
          setVoiceNotice("Could not access the selected microphone. Check your audio settings or type below.");
        }
        return;
      }
    }

    try {
      const rec = new Recognition();
      rec.lang = navigator?.language?.startsWith("en") ? navigator.language : "en-US";
      rec.interimResults = true;
      rec.continuous = true;
      rec.maxAlternatives = 1;

      rec.onstart = () => {
        setProcessing(false);
        setListening(true);
        startWaveform();
      };

      rec.onsoundstart = () => {
        speechEnergyRef.current = 0.72;
      };

      rec.onspeechstart = () => {
        speechEnergyRef.current = 0.95;
      };

      rec.onresult = (event) => {
        if (speakingRef.current) return;
        speechEnergyRef.current = 0.95;
        let interim = "";
        for (let i = event.resultIndex; i < event.results.length; i += 1) {
          const chunk = event.results[i]?.[0]?.transcript || "";
          if (event.results[i].isFinal) {
            finalBufferRef.current = `${finalBufferRef.current} ${chunk}`.trim();
          } else {
            interim += chunk;
          }
        }
        const combinedPreview = `${finalBufferRef.current} ${interim}`.trim();
        setInterimText(combinedPreview);

        if (finalBufferRef.current.trim()) {
          clearSilenceTimer();
          silenceTimerRef.current = setTimeout(() => {
            finishListeningAndSubmit();
          }, 2000);
        }
      };

      rec.onerror = (event) => {
        const errCode = event?.error || "unknown";
        if (errCode === "not-allowed" || errCode === "service-not-allowed") {
          setVoiceNotice("Microphone permission was denied. Allow mic access or type your message.");
        } else if (errCode === "audio-capture") {
          setVoiceNotice("No audio was captured from your microphone. Check your default mic in OS settings.");
        } else if (errCode === "network") {
          setVoiceNotice("Browser speech service is unavailable offline or blocked. Please type your message.");
        } else if (errCode === "no-speech") {
          if (finalBufferRef.current.trim()) {
            finishListeningAndSubmit();
            return;
          }
          setVoiceNotice("No speech detected. Speak clearly into your microphone and tap Retry, or type below.");
        } else if (errCode !== "aborted") {
          setVoiceNotice("Voice recognition could not complete. Tap Retry or type your message.");
        }
        clearSilenceTimer();
        stopWaveform();
        setListening(false);
        setProcessing(false);
      };

      rec.onend = () => {
        clearSilenceTimer();
        stopWaveform();
        const leftover = finalBufferRef.current.trim();
        setListening(false);
        setProcessing(false);
        if (leftover && onFinalSpeech) {
          finalBufferRef.current = "";
          setInterimText("");
          onFinalSpeech(leftover);
        }
      };

      recRef.current = rec;
      rec.start();
    } catch {
      setVoiceNotice("Voice input could not start in this browser. Please type your message.");
      stopWaveform();
      setListening(false);
      setProcessing(false);
    }
  }, [
    Recognition,
    clearSilenceTimer,
    finishListeningAndSubmit,
    onFinalSpeech,
    refreshDevices,
    selectedDeviceId,
    startWaveform,
    stopSpeaking,
    stopWaveform,
  ]);

  const speak = useCallback(
    (text, force = false) => {
      if (!ttsSupported || (!voiceEnabled && !force) || !text) return;
      try {
        if (listening) {
          cancelListening();
        }
        window.speechSynthesis.cancel();
        window.speechSynthesis.resume?.();

        const plain = String(text)
          .replace(/###\s+/g, "")
          .replace(/\*\*/g, "")
          .replace(/`([^`]+)`/g, "$1")
          .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
          .slice(0, 700);
        const utter = new SpeechSynthesisUtterance(plain);
        const chosenVoice =
          voiceRef.current ||
          pickBestEnglishVoice(window.speechSynthesis.getVoices(), selectedVoiceURI);
        if (chosenVoice) {
          utter.voice = chosenVoice;
          utter.lang = chosenVoice.lang;
        } else {
          utter.lang = "en-US";
        }
        // Child-like cheerful, bright & natural talking voice
        utter.pitch = 1.55;
        utter.rate = 1.05;
        utter.onstart = () => {
          speakingRef.current = true;
          setSpeaking(true);
        };
        utter.onend = () => {
          speakingRef.current = false;
          setSpeaking(false);
        };
        utter.onerror = () => {
          speakingRef.current = false;
          setSpeaking(false);
        };
        window.speechSynthesis.speak(utter);
      } catch {
        speakingRef.current = false;
        setSpeaking(false);
      }
    },
    [cancelListening, listening, selectedVoiceURI, ttsSupported, voiceEnabled]
  );

  return {
    speechSupported,
    ttsSupported,
    listening,
    processing,
    speaking,
    audioLevels,
    activeVoiceName,
    availableVoices,
    selectedVoiceURI,
    setSelectedVoiceURI,
    interimText,
    devices,
    selectedDeviceId,
    setSelectedDeviceId,
    voiceEnabled,
    setVoiceEnabled,
    voiceNotice,
    setVoiceNotice,
    startListening,
    finishListeningAndSubmit,
    cancelListening,
    speak,
    stopSpeaking,
  };
}
