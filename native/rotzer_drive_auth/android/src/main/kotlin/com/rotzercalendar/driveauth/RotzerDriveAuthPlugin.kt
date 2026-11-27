package com.rotzercalendar.driveauth

import android.app.Activity
import android.content.Intent
import android.content.IntentSender
import android.os.Handler
import android.os.Looper
import com.google.android.gms.auth.api.identity.AuthorizationRequest
import com.google.android.gms.auth.api.identity.AuthorizationResult
import com.google.android.gms.auth.api.identity.Identity
import com.google.android.gms.common.api.ApiException
import com.google.android.gms.common.api.Scope
import io.flutter.embedding.engine.plugins.FlutterPlugin
import io.flutter.embedding.engine.plugins.activity.ActivityAware
import io.flutter.embedding.engine.plugins.activity.ActivityPluginBinding
import io.flutter.plugin.common.PluginRegistry
import org.json.JSONObject

class RotzerDriveAuthPlugin :
    FlutterPlugin,
    ActivityAware,
    PluginRegistry.ActivityResultListener {

    companion object {
        private const val REQUEST_CODE = 24061
        private const val DRIVE_FILE_SCOPE =
            "https://www.googleapis.com/auth/drive.file"

        @Volatile
        private var instance: RotzerDriveAuthPlugin? = null

        @JvmStatic
        fun beginAuthorization(): String {
            val plugin = instance ?: return "unavailable"
            plugin.beginAuthorizationOnMainThread()
            return "started"
        }

        @JvmStatic
        fun pollAuthorizationResult(): String {
            return instance?.authorizationResult ?: """{"status":"error"}"""
        }
    }

    private val mainHandler = Handler(Looper.getMainLooper())
    @Volatile
    private var activity: Activity? = null
    private var activityBinding: ActivityPluginBinding? = null
    @Volatile
    private var authorizationResult = """{"status":"pending"}"""

    override fun onAttachedToEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        instance = this
    }

    override fun onDetachedFromEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        detachActivityBinding()
        if (instance === this) {
            instance = null
        }
    }

    override fun onAttachedToActivity(binding: ActivityPluginBinding) {
        activity = binding.activity
        activityBinding = binding
        binding.addActivityResultListener(this)
        instance = this
    }

    override fun onDetachedFromActivityForConfigChanges() {
        detachActivityBinding()
        activity = null
    }

    override fun onReattachedToActivityForConfigChanges(binding: ActivityPluginBinding) {
        onAttachedToActivity(binding)
    }

    override fun onDetachedFromActivity() {
        detachActivityBinding()
        activity = null
    }

    private fun detachActivityBinding() {
        activityBinding?.removeActivityResultListener(this)
        activityBinding = null
    }

    private fun beginAuthorizationOnMainThread() {
        authorizationResult = """{"status":"pending"}"""
        mainHandler.post {
            val currentActivity = activity
            if (currentActivity == null) {
                publishError("Google sign-in is unavailable.")
                return@post
            }

            val request = AuthorizationRequest.builder()
                .setRequestedScopes(listOf(Scope(DRIVE_FILE_SCOPE)))
                .build()

            Identity.getAuthorizationClient(currentActivity)
                .authorize(request)
                .addOnSuccessListener { result ->
                    handleAuthorizationResult(result, currentActivity)
                }
                .addOnFailureListener {
                    publishError("Google authorization failed. Try again.")
                }
        }
    }

    private fun handleAuthorizationResult(
        result: AuthorizationResult,
        currentActivity: Activity,
    ) {
        if (result.hasResolution()) {
            val pendingIntent = result.pendingIntent
            if (pendingIntent == null) {
                publishError("Google authorization could not be opened.")
                return
            }
            try {
                currentActivity.startIntentSenderForResult(
                    pendingIntent.intentSender,
                    REQUEST_CODE,
                    null,
                    0,
                    0,
                    0,
                )
            } catch (_: IntentSender.SendIntentException) {
                publishError("Google authorization could not be opened.")
            }
            return
        }

        publishAccessToken(result.accessToken)
    }

    override fun onActivityResult(
        requestCode: Int,
        resultCode: Int,
        data: Intent?,
    ): Boolean {
        if (requestCode != REQUEST_CODE) {
            return false
        }
        if (resultCode != Activity.RESULT_OK || data == null) {
            publishError("Google Drive access was not granted.")
            return true
        }

        val currentActivity = activity
        if (currentActivity == null) {
            publishError("Google sign-in is unavailable.")
            return true
        }

        try {
            val result = Identity.getAuthorizationClient(currentActivity)
                .getAuthorizationResultFromIntent(data)
            publishAccessToken(result.accessToken)
        } catch (_: ApiException) {
            publishError("Google authorization could not be completed.")
        }
        return true
    }

    private fun publishAccessToken(accessToken: String?) {
        if (accessToken.isNullOrBlank()) {
            publishError("Google did not return a Drive access token.")
            return
        }
        authorizationResult = JSONObject()
            .put("status", "success")
            .put("access_token", accessToken)
            .toString()
    }

    private fun publishError(message: String) {
        authorizationResult = JSONObject()
            .put("status", "error")
            .put("message", message)
            .toString()
    }
}
