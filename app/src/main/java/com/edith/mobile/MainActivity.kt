package com.edith.mobile

import android.content.Context
import android.content.Intent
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
import android.widget.Button
import android.widget.LinearLayout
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
import javax.net.ssl.SSLContext
import javax.net.ssl.TrustManager
import javax.net.ssl.X509TrustManager
import java.util.UUID
import java.util.concurrent.TimeUnit

class MainActivity : AppCompatActivity() {
    private lateinit var status: TextView
    private lateinit var details: TextView
    private var socket: WebSocket? = null
    private val handler = Handler(Looper.getMainLooper())
    private var sequence = 0
    private var client: OkHttpClient? = null

    private val scanner = registerForActivityResult(ScanContract()) { result ->
        result.contents?.let { handleQr(it) }
    }

    private val statusLoop = object : Runnable {
        override fun run() {
            socket?.send(envelope("status", nextSequence(), phoneData()).toString())
            handler.postDelayed(this, 30_000)
        }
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
            details.text = "Paired with ${prefs.getString("host", "")}:${prefs.getInt("port", 8765)}"
            connectSaved()
        }
    }

    private fun buildUi() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setPadding(28, 48, 28, 28)
            setBackgroundColor(0xFF050B14.toInt())
        }
        fun text(value: String, size: Float) = TextView(this).apply {
            text = value; textSize = size; setTextColor(0xFFE6F6FF.toInt())
            setPadding(0, 12, 0, 12)
        }
        root.addView(text("EDITH", 32f))
        root.addView(text("Personal device link", 17f))
        status = text("NOT CONNECTED", 18f)
        root.addView(status)
        details = text("Scan the pairing QR displayed by EDITH Desktop.", 14f)
        root.addView(details)
        val scan = Button(this).apply {
            text = "Scan desktop pairing QR"
            setOnClickListener {
                scanner.launch(ScanOptions().setDesiredBarcodeFormats(ScanOptions.QR_CODE)
                    .setPrompt("Scan the QR shown on EDITH Desktop")
                    .setBeepEnabled(false).setOrientationLocked(false))
            }
        }
        root.addView(scan)
        root.addView(Button(this).apply {
            text = "Reconnect"
            setOnClickListener { connectSaved() }
        })
        root.addView(Button(this).apply {
            text = "Disconnect"
            setOnClickListener {
                handler.removeCallbacks(statusLoop)
                socket?.close(1000, "User disconnected")
                socket = null
                showStatus("DISCONNECTED")
            }
        })
        setContentView(root)
    }

    private fun handleQr(raw: String) {
        try {
            val qr = JSONObject(raw)
            require(qr.getInt("v") == 1 && qr.getString("scheme") == "https")
            val host = qr.getString("host")
            val port = qr.getInt("port")
            val code = qr.getString("code")
            val fingerprint = qr.getString("fingerprint_sha256").lowercase()
            require(fingerprint.matches(Regex("[0-9a-f]{64}")))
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
                        if (!response.isSuccessful) throw IllegalStateException("Pairing rejected: HTTP ${response.code}")
                        val token = JSONObject(response.body?.string().orEmpty()).getString("token")
                        prefs.edit().putString("device_id", deviceId).putString("token", token)
                            .putString("host", host).putInt("port", port)
                            .putString("fingerprint", fingerprint).apply()
                    }
                    runOnUiThread {
                        details.text = "Paired securely with $host"
                        connectSaved()
                    }
                } catch (error: Exception) {
                    runOnUiThread { showStatus("PAIRING FAILED: ${error.message}") }
                }
            }.start()
        } catch (error: Exception) {
            showStatus("INVALID PAIRING QR: ${error.message}")
        }
    }

    private fun connectSaved() {
        val prefs = securePrefs()
        val host = prefs.getString("host", null) ?: return showStatus("SCAN THE DESKTOP QR FIRST")
        val token = prefs.getString("token", null) ?: return showStatus("PAIRING REQUIRED")
        val port = prefs.getInt("port", 8765)
        val fingerprint = prefs.getString("fingerprint", null) ?: return showStatus("PAIR AGAIN")
        Thread {
            try {
                val pinned = pinnedClient(fingerprint)
                client = pinned
                val request = Request.Builder().url("wss://$host:$port/ws")
                    .header("Authorization", "Bearer $token").build()
                socket = pinned.newWebSocket(request, object : WebSocketListener() {
                    override fun onOpen(webSocket: WebSocket, response: Response) {
                        val deviceId = prefs.getString("device_id", "") ?: ""
                        webSocket.send(envelope("hello", 0, JSONObject()
                            .put("device_id", deviceId)
                            .put("name", Build.MODEL ?: "Android phone")
                            .put("simulated", false)).toString())
                        webSocket.send(envelope("status", nextSequence(), phoneData()).toString())
                        runOnUiThread { showStatus("CONNECTED SECURELY") }
                        handler.postDelayed(statusLoop, 30_000)
                    }
                    override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                        handler.removeCallbacks(statusLoop)
                        runOnUiThread { showStatus("CONNECTION ERROR: ${t.message}") }
                    }
                    override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                        handler.removeCallbacks(statusLoop)
                        runOnUiThread { showStatus("DISCONNECTED") }
                    }
                })
            } catch (error: Exception) {
                runOnUiThread { showStatus("CONNECTION FAILED: ${error.message}") }
            }
        }.start()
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
        val battery = registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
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
        if (::status.isInitialized) status.text = value
    }

    override fun onDestroy() {
        handler.removeCallbacks(statusLoop)
        socket?.close(1000, "Activity closed")
        super.onDestroy()
    }
}
