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
 * Pont Java <-> Python sans aucun appel de méthode d'app depuis Python.
 * Au chargement de la classe, un thread démarre et lit des commandes dans les
 * propriétés système Java (cmdvocal.cmd.N). Il y répond dans cmdvocal.res.N et
 * publie l'état d'écoute dans cmdvocal.status / cmdvocal.result.
 * Python n'utilise que java.lang.System, que pyjnius sait toujours trouver.
 */
public class VoiceBridge implements RecognitionListener {
    private static final VoiceBridge I = new VoiceBridge();

    static {
        System.setProperty("cmdvocal.alive", "1");
        Thread t = new Thread(new Runnable() {
            @Override public void run() { I.loop(); }
        }, "VoiceBridgeLoop");
        t.setDaemon(true);
        t.start();
    }

    /** Appelée seulement pour forcer l'initialisation de la classe. */
    public static String start(String x) { return "ok"; }

    private volatile String status = "idle";
    private Model model;
    private SpeechService service;
    private TextToSpeech tts;
    private volatile boolean ttsReady = false;

    private void loop() {
        int next = 1;
        while (true) {
            try { Thread.sleep(80); } catch (InterruptedException e) { return; }
            String key = "cmdvocal.cmd." + next;
            String cmd = System.getProperty(key);
            if (cmd == null) continue;
            System.clearProperty(key);
            String[] p = cmd.split("\u001f", -1);
            String res;
            try {
                res = run(p);
            } catch (Throwable e) {
                res = "error:" + e;
                if ("listen".equals(p[0])) publish("error", String.valueOf(e));
            }
            System.setProperty("cmdvocal.res." + next, res);
            next++;
        }
    }

    private String run(String[] p) throws Exception {
        switch (p[0]) {
            case "load":    model = new Model(p[1]); return "ok";
            case "listen":  listen(p[1], Integer.parseInt(p[2])); return "ok";
            case "stop":    stop(); return "ok";
            case "initTts": initTts(); return "ok";
            case "say":     say(p[1]); return "ok";
            default:        return "error:commande inconnue " + p[0];
        }
    }

    private void publish(String st, String res) {
        status = st;
        System.setProperty("cmdvocal.result", res == null ? "" : res);
        System.setProperty("cmdvocal.status", st);
    }

    private void listen(String grammar, int timeoutMs) throws Exception {
        if (model == null) throw new IllegalStateException("modèle non chargé");
        stop();
        publish("listening", "");
        Recognizer rec = new Recognizer(model, 16000.0f, grammar);
        service = new SpeechService(rec, 16000.0f);
        service.startListening(this, timeoutMs);
    }

    private void stop() {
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

    private void initTts() {
        Context ctx = org.kivy.android.PythonActivity.mActivity;
        tts = new TextToSpeech(ctx, new TextToSpeech.OnInitListener() {
            @Override public void onInit(int s) {
                if (s == TextToSpeech.SUCCESS && tts != null) {
                    ttsReady = tts.setLanguage(Locale.FRANCE) >= 0;
                }
            }
        });
    }

    private void say(String text) {
        if (tts != null && ttsReady) {
            tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "cmdvocal");
        }
    }

    @Override public void onPartialResult(String hypothesis) { }

    @Override public void onResult(String hypothesis) {
        try {
            String t = new JSONObject(hypothesis).optString("text", "");
            if (!t.isEmpty()) publish("result", t);
        } catch (Exception e) {
            publish("error", String.valueOf(e));
        }
    }

    @Override public void onFinalResult(String hypothesis) { }

    @Override public void onError(Exception exception) {
        publish("error", String.valueOf(exception));
    }

    @Override public void onTimeout() {
        if (!"result".equals(status)) publish("timeout", "");
    }
}
