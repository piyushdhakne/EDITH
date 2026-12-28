package com.edith.mobile

import android.content.Context
import android.content.IntentFilter
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.BatteryManager
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.os.StatFs
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import org.json.JSONObject
import java.security.MessageDigest
import java.security.SecureRandom
import java.security.cert.CertificateException
import java.security.cert.X509Certificate
import java.util.UUID
import java.util.concurrent.TimeUnit
import javax.net.ssl.SSLContext
import javax.net.ssl.TrustManager
import javax.net.ssl.X509TrustManager

class MainActivity : AppCompatActivity() {
    companion object {
        private const val STATUS_INTERVAL_MS = 15_000L
        private const val MAX_RETRY_MS = 60_000L
    }

    private lateinit var status: TextView
    private lateinit var details: TextView
    private lateinit var lastSync: TextView
    private lateinit var reconnectButton: Button
    private var socket: WebSocket? = null
    private val handler = Handler(Looper.getMainLooper())
    private var sequence = 0
    private var helloMessageId: String? = null
    private var pendingStatusId: String? = null
    @Volatile private var connecting = false
    @Volatile private var manuallyDisconnected = false
    private var reconnectAttempt = 0
    private var client: OkHttpClient? = null

    private val reconnectRunnable = Runnable { connectSaved(manualRequest = false) }
    private val statusLoop = object : Runnable {
        override fun run() {
            val activeSocket = socket ?: return
            if (!sendStatus(activeSocket)) {
                showStatus("CONNECTION LOST · RECONNECTING")
                activeSocket.cancel()
                return
            }
            handler.postDelayed(this, STATUS_INTERVAL_MS)
        }
    }

    private val scanner = registerForActivityResult(ScanContract()) { result ->
        result.contents?.let { handleQr(it) }
    }

    private fun securePrefs() = EncryptedSharedPreferences.create(
        this, "edith_secure",
        MasterKey.Builder(this).setKeyScheme(MasterKey.KeyScheme.AES256_GCM).build(),
        EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
        EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
    )

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        buildUi()
        val prefs = securePrefs()
        if (prefs.contains("token")) {
            details.text = "Paired PC · ${prefs.getString("host", "")}:${prefs.getInt("port", 8765)}"
            connectSaved(manualRequest = false)
        }
    }

    private fun buildUi() {
        val scroll = ScrollView(this).apply { setBackgroundColor(0xFF07111D.toInt()) }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setPadding(dp(24), dp(36), dp(24), dp(28))
        }
        fun text(value: String, size: Float, color: Int = 0xFFE7F3FC.toInt()) =
            TextView(this).apply {
                text = value
                textSize = size
                setTextColor(color)
                setPadding(0, dp(7), 0, dp(7))
                gravity = Gravity.CENTER
            }
        val brand = text("E.", 38f, 0xFF59D7F2.toInt())
        brand.setTypeface(null, android.graphics.Typeface.BOLD)
        root.addView(brand)
        val heading = text("EDITH DEVICE LINK", 19f)
        heading.setTypeface(null, android.graphics.Typeface.BOLD)
        root.addView(heading)
        root.addView(text("Your phone's live status, sent securely to your PC.", 13f, 0xFF91A7B8.toInt()))

        val statusPanel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(dp(18), dp(18), dp(18), dp(18))
            setBackgroundColor(0xFF102337.toInt())
        }
        status = text("NOT CONNECTED", 17f, 0xFFFFC66D.toInt())
        status.setTypeface(null, android.graphics.Typeface.BOLD)
        details = text("Scan the one-time QR code shown by EDITH Desktop.", 13f, 0xFFB5C7D4.toInt())
        lastSync = text("No telemetry sent yet", 12f, 0xFF829AAA.toInt())
        statusPanel.addView(status)
        statusPanel.addView(details)
        statusPanel.addView(lastSync)
        root.addView(statusPanel, LinearLayout.LayoutParams(-1, -2).apply {
            bottomMargin = dp(18)
        })

        val scan = button("SCAN DESKTOP QR") {
            scanner.launch(ScanOptions().setDesiredBarcodeFormats(ScanOptions.QR_CODE)
                .setPrompt("Scan the QR shown on EDITH Desktop")
                .setBeepEnabled(false).setOrientationLocked(false))
        }
        root.addView(scan)
        reconnectButton = button("RECONNECT") { connectSaved(manualRequest = true) }
        root.addView(reconnectButton)
        root.addView(button("DISCONNECT") { disconnectByUser() })
        val note = text(
            "EDITH Mobile is only a telemetry link. It does not run an AI assistant. " +
                "Keep this app open while you want live phone status updates.",
            12f, 0xFF829AAA.toInt()
        )
        note.setPadding(dp(8), dp(20), dp(8), 0)
        root.addView(note)
        scroll.addView(root)
        setContentView(scroll)
    }

    private fun button(caption: String, action: () -> Unit) = Button(this).apply {
        text = caption
        isAllCaps = false
        setOnClickListener { action() }
        layoutParams = LinearLayout.LayoutParams(-1, -2).apply {
            bottomMargin = dp(10)
        }
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private fun handleQr(raw: String) {
        try {
            val qr = JSONObject(raw)
            require(qr.getInt("v") == 1 && qr.getString("scheme") == "https")
            val host = qr.getString("host").trim()
            val port = qr.getInt("port")
            val code = qr.getString("code")
            val fingerprint = qr.getString("fingerprint_sha256").lowercase()
            require(host.isNotBlank() && host.length <= 253)
            require(port in 1..65535)
            require(code.matches(Regex("[0-9]{8}")))
            require(fingerprint.matches(Regex("[0-9a-f]{64}")))
            manuallyDisconnected = false
            handler.removeCallbacks(reconnectRunnable)
            handler.removeCallbacks(statusLoop)
            socket?.cancel()
            socket = null
            connecting = false
            showStatus("VERIFYING DESKTOP CERTIFICATE")
            Thread {
                try {
                    val pinned = pinnedClient(fingerprint)
                    val prefs = securePrefs()
                    val deviceId = prefs.getString("device_id", null) ?: UUID.randomUUID().toString()
                    val body = JSONObject().put("code", code).put("device_id", deviceId)
                        .put("name", Build.MODEL ?: "Android phone")
                    val request = Request.Builder().url("https://$host:$port/pair")
                        .post(body.toString().toRequestBody("application/json".toMediaType())).build()
                    pinned.newCall(request).execute().use { response ->
                        if (!response.isSuccessful)
                            throw IllegalStateException("Pairing rejected: HTTP ${response.code}")
                        val token = JSONObject(response.body?.string().orEmpty()).getString("token")
                        prefs.edit().putString("device_id", deviceId).putString("token", token)
                            .putString("host", host).putInt("port", port)
                            .putString("fingerprint", fingerprint).apply()
                    }
                    runOnUiThread {
                        details.text = "Paired securely with $host:$port"
                        sequence = 0
                        connectSaved(manualRequest = false)
                    }
                } catch (error: Exception) {
                    showStatus("PAIRING FAILED · ${error.message ?: "Unknown error"}")
                }
            }.start()
        } catch (error: Exception) {
            showStatus("INVALID PAIRING QR · ${error.message ?: "Invalid data"}")
        }
    }

    private fun connectSaved(manualRequest: Boolean) {
        if (manualRequest) manuallyDisconnected = false
        if (manuallyDisconnected || connecting || socket != null) return
        val prefs = securePrefs()
        val host = prefs.getString("host", null)
            ?: return showStatus("SCAN THE DESKTOP QR FIRST")
        val token = prefs.getString("token", null)
            ?: return showStatus("PAIRING REQUIRED")
        val port = prefs.getInt("port", 8765)
        val fingerprint = prefs.getString("fingerprint", null)
            ?: return showStatus("PAIR AGAIN")
        connecting = true
        showStatus("CONNECTING SECURELY")
        Thread {
            try {
                val pinned = pinnedClient(fingerprint)
                client = pinned
                val request = Request.Builder().url("wss://$host:$port/ws")
                    .header("Authorization", "Bearer $token").build()
                val newSocket = pinned.newWebSocket(request, socketListener(prefs))
                socket = newSocket
            } catch (error: Exception) {
                connecting = false
                showStatus("CONNECTION FAILED · ${error.message ?: "Unknown error"}")
                scheduleReconnect()
            }
        }.start()
    }

    private fun socketListener(prefs: android.content.SharedPreferences) =
        object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) {
                connecting = false
                if (manuallyDisconnected || isFinishing || isDestroyed) {
                    webSocket.close(1000, "Connection cancelled")
                    return
                }
                val deviceId = prefs.getString("device_id", "") ?: ""
                val hello = envelope("hello", 0, JSONObject()
                    .put("device_id", deviceId)
                    .put("name", Build.MODEL ?: "Android phone")
                    .put("simulated", false))
                helloMessageId = hello.getString("id")
                if (!webSocket.send(hello.toString())) {
                    webSocket.cancel()
                    return
                }
                runOnUiThread { showStatus("AUTHENTICATING WITH EDITH PC") }
            }

            override fun onMessage(webSocket: WebSocket, text: String) {
                if (manuallyDisconnected || isFinishing || isDestroyed) return
                try {
                    val reply = JSONObject(text)
                    when (reply.optString("type")) {
                        "ack" -> {
                            val id = reply.optString("id")
                            if (id == helloMessageId) {
                                reconnectAttempt = 0
                                runOnUiThread {
                                    showStatus("CONNECTED SECURELY")
                                    details.text = "Paired PC · ${prefs.getString("host", "")}:${prefs.getInt("port", 8765)}"
                                    if (!sendStatus(webSocket)) {
                                        showStatus("COULD NOT SEND TELEMETRY")
                                        webSocket.cancel()
                                    } else {
                                        handler.removeCallbacks(statusLoop)
                                        handler.postDelayed(statusLoop, STATUS_INTERVAL_MS)
                                    }
                                }
                            } else if (id == pendingStatusId) {
                                runOnUiThread {
                                    lastSync.text = "Last sync · " +
                                        java.text.SimpleDateFormat("HH:mm:ss", java.util.Locale.getDefault())
                                            .format(java.util.Date())
                                }
                            }
                        }
                        "error" -> {
                            val reason = reply.optString("reason", "Desktop rejected the session")
                            showStatus("EDITH REJECTED CONNECTION · $reason")
                            webSocket.close(1008, "Session rejected")
                        }
                    }
                } catch (_: Exception) {
                    showStatus("INVALID RESPONSE FROM EDITH PC")
                    webSocket.close(1002, "Invalid server response")
                }
            }

            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                if (socket === webSocket) socket = null
                connecting = false
                handler.removeCallbacks(statusLoop)
                showStatus("CONNECTION LOST · ${t.message ?: "Retrying"}")
                scheduleReconnect()
            }

            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                if (socket === webSocket) socket = null
                connecting = false
                handler.removeCallbacks(statusLoop)
                if (manuallyDisconnected) {
                    showStatus("DISCONNECTED")
                } else {
                    showStatus("DISCONNECTED · RECONNECTING")
                    scheduleReconnect()
                }
            }
        }

    private fun scheduleReconnect() {
        if (manuallyDisconnected || isFinishing || isDestroyed) return
        val delay = minOf(5_000L * (1L shl reconnectAttempt.coerceAtMost(4)), MAX_RETRY_MS)
        reconnectAttempt = (reconnectAttempt + 1).coerceAtMost(5)
        handler.removeCallbacks(reconnectRunnable)
        handler.postDelayed(reconnectRunnable, delay)
    }

    private fun sendStatus(webSocket: WebSocket): Boolean {
        val message = envelope("status", nextSequence(), phoneData())
        pendingStatusId = message.getString("id")
        return webSocket.send(message.toString())
    }

    private fun disconnectByUser() {
        manuallyDisconnected = true
        handler.removeCallbacks(statusLoop)
        handler.removeCallbacks(reconnectRunnable)
        socket?.close(1000, "User disconnected")
        socket = null
        connecting = false
        showStatus("DISCONNECTED")
    }

    private fun pinnedClient(expectedFingerprint: String): OkHttpClient {
        val trust = object : X509TrustManager {
            override fun getAcceptedIssuers(): Array<X509Certificate> = emptyArray()
            override fun checkClientTrusted(chain: Array<out X509Certificate>, authType: String) {}
            override fun checkServerTrusted(chain: Array<out X509Certificate>, authType: String) {
                if (chain.isEmpty()) throw CertificateException("Missing desktop certificate")
                val actual = MessageDigest.getInstance("SHA-256").digest(chain[0].encoded)
                    .joinToString("") { "%02x".format(it) }
                if (!actual.equals(expectedFingerprint, ignoreCase = true))
                    throw CertificateException("Desktop certificate fingerprint mismatch")
            }
        }
        val context = SSLContext.getInstance("TLS").apply {
            init(null, arrayOf<TrustManager>(trust), SecureRandom())
        }
        return OkHttpClient.Builder().sslSocketFactory(context.socketFactory, trust)
            .hostnameVerifier { _, _ -> true }
            .connectTimeout(8, TimeUnit.SECONDS).readTimeout(0, TimeUnit.MILLISECONDS).build()
    }

    private fun envelope(type: String, seq: Int, data: JSONObject) = JSONObject()
        .put("v", 1).put("type", type).put("id", UUID.randomUUID().toString())
        .put("seq", seq).put("ts", System.currentTimeMillis() / 1000.0).put("data", data)

    private fun nextSequence(): Int { sequence += 1; return sequence }

    private fun phoneData(): JSONObject {
        val battery = registerReceiver(null, IntentFilter("android.intent.action.BATTERY_CHANGED"))
        val level = battery?.getIntExtra(BatteryManager.EXTRA_LEVEL, -1) ?: -1
        val scale = battery?.getIntExtra(BatteryManager.EXTRA_SCALE, 100) ?: 100
        val percent = if (level >= 0 && scale > 0) (level * 100 / scale) else -1
        val statusCode = battery?.getIntExtra(BatteryManager.EXTRA_STATUS, -1) ?: -1
        val charging = statusCode == BatteryManager.BATTERY_STATUS_CHARGING ||
            statusCode == BatteryManager.BATTERY_STATUS_FULL
        val temperature = battery?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, -1) ?: -1
        val connectivity = getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        val network = connectivity.activeNetwork?.let { connectivity.getNetworkCapabilities(it) }
        val networkName = when {
            network?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) == true -> "Wi-Fi"
            network?.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) == true -> "Cellular"
            network?.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET) == true -> "Ethernet"
            else -> "Offline"
        }
        val storage = StatFs(Environment.getDataDirectory().path).availableBytes / 1_000_000_000.0
        val power = getSystemService(Context.POWER_SERVICE) as PowerManager
        val data = JSONObject().put("model", Build.MODEL ?: "Android")
            .put("android_version", Build.VERSION.RELEASE ?: "Unknown")
            .put("charging", charging).put("network", networkName)
            .put("free_storage_gb", storage).put("screen_on", power.isInteractive)
        if (percent in 0..100) data.put("battery_percent", percent)
        if (temperature >= 0) data.put("battery_temp_c", temperature / 10.0)
        return data
    }

    private fun showStatus(value: String) {
        if (!::status.isInitialized) return
        runOnUiThread {
            status.text = value
            val connected = value.startsWith("CONNECTED SECURELY")
            status.setTextColor(if (connected) 0xFF71E1B4.toInt() else 0xFFFFC66D.toInt())
        }
    }

    override fun onDestroy() {
        manuallyDisconnected = true
        handler.removeCallbacks(statusLoop)
        handler.removeCallbacks(reconnectRunnable)
        socket?.close(1000, "Activity closed")
        socket = null
        client?.dispatcher?.executorService?.shutdown()
        client?.connectionPool?.evictAll()
        super.onDestroy()
    }
}