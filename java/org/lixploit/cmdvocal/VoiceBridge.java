package org.lixploit.cmdvocal;

import android.content.Context;
import android.speech.tts.TextToSpeech;
import java.util.Locale;
import org.json.JSONObject;
import org.vosk.Model;
import org.vosk.Recognizer;
import org.vosk.android.RecognitionListener;
import org.vosk.android.SpeechService;

/**
 * Pont Java : Vosk et la synthèse vocale vivent ici, Python n'a qu'à appeler
 * des méthodes et lire les champs `status` et `lastResult`.
 * Cela évite les « proxys » pyjnius (PythonJavaClass), introuvables dans l'APK.
 */
public class VoiceBridge implements RecognitionListener {
    private static final VoiceBridge I = new VoiceBridge();

    /** Seul point d'entrée appelé depuis Python : texte en entrée, texte en sortie. */
    public static String call(String cmd) {
        String[] p = cmd.split("\u001f", -1);
        try {
            switch (p[0]) {
                case "load":    I.load(p[1]); return "ok";
                case "listen":  I.listen(p[1], Integer.parseInt(p[2])); return "ok";
                case "stop":    I.stop(); return "ok";
                case "initTts": I.initTts(); return "ok";
                case "say":     I.say(p[1]); return "ok";
                case "status":  return I.status;
                case "result":  return I.lastResult == null ? "" : I.lastResult;
                default:        return "error:commande inconnue " + p[0];
            }
        } catch (Throwable e) {
            return "error:" + e;
        }
    }

    public volatile String status = "idle";   // idle | listening | result | timeout | error
    public volatile String lastResult = null;

    private Model model;
    private SpeechService service;
    private TextToSpeech tts;
    private volatile boolean ttsReady = false;

    public void load(String path) throws Exception {
        model = new Model(path);
    }

    public void listen(String grammar, int timeoutMs) throws Exception {
        stop();
        lastResult = null;
        status = "listening";
        Recognizer rec = new Recognizer(model, 16000.0f, grammar);
        service = new SpeechService(rec, 16000.0f);
        service.startListening(this, timeoutMs);
    }

    public void stop() {
        if (service != null) {
            try {
                service.stop();
                service.shutdown();
            } catch (Exception e) {
                // ignoré : on libère simplement
            }
            service = null;
        }
    }

    public void initTts() {
        Context ctx = org.kivy.android.PythonActivity.mActivity;
        tts = new TextToSpeech(ctx, new TextToSpeech.OnInitListener() {
            @Override
            public void onInit(int s) {
                if (s == TextToSpeech.SUCCESS && tts != null) {
                    ttsReady = tts.setLanguage(Locale.FRANCE) >= 0;
                }
            }
        });
    }

    public void say(String text) {
        if (tts != null && ttsReady) {
            tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "cmdvocal");
        }
    }

    @Override public void onPartialResult(String hypothesis) { }

    @Override public void onResult(String hypothesis) {
        try {
            String t = new JSONObject(hypothesis).optString("text", "");
            if (!t.isEmpty()) {
                lastResult = t;
                status = "result";
            }
        } catch (Exception e) {
            status = "error";
        }
    }

    @Override public void onFinalResult(String hypothesis) { }

    @Override public void onError(Exception exception) { status = "error"; }

    @Override public void onTimeout() {
        if (!"result".equals(status)) status = "timeout";
    }
}
