package com.jobby.jobby_job_finder

import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    override fun configureFlutterEngine(engine: FlutterEngine) {
        super.configureFlutterEngine(engine)
        MethodChannel(engine.dartExecutor.binaryMessenger, "jobby/capture")
            .setMethodCallHandler { call, result ->
                if (call.method == "externalFilesPath") {
                    val path = getExternalFilesDir(null)?.absolutePath
                    if (path == null) {
                        result.error("storage", "External app storage is unavailable", null)
                    } else {
                        result.success(path)
                    }
                } else {
                    result.notImplemented()
                }
            }
    }
}
