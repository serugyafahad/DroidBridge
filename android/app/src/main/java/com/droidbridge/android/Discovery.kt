package com.droidbridge.android

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.Environment
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import java.io.File

data class FoundPackage(val path:String,val name:String,val kind:String,val bytes:Long,val modified:Long,val label:String="",val packageId:String="",val version:String="")
object Discovery {
    fun permitted(c:Context):Boolean = if(Build.VERSION.SDK_INT>=30) Environment.isExternalStorageManager() else c.checkSelfPermission(Manifest.permission.READ_EXTERNAL_STORAGE)==PackageManager.PERMISSION_GRANTED
    @Suppress("DEPRECATION")
    suspend fun scan(c:Context, publish:suspend (List<FoundPackage>)->Unit) {
        val roots=linkedSetOf(Environment.getExternalStorageDirectory())
        c.getExternalFilesDirs(null).filterNotNull().forEach { f ->
            val path=f.absolutePath.substringBefore("/Android/data/")
            if(path!=f.absolutePath) roots.add(File(path))
        }
        val visited=HashSet<String>()
        val results=ArrayList<FoundPackage>()
        val stack=java.util.ArrayDeque<File>()
        roots.forEach { stack.add(it) }
        var last=android.os.SystemClock.elapsedRealtime()
        while(stack.isNotEmpty()) {
            currentCoroutineContext().ensureActive()
            val f=stack.removeLast()
            val key=runCatching { f.canonicalPath }.getOrNull() ?: continue
            if(!visited.add(key)) continue
            if(f.isDirectory) {
                if(key.endsWith("/Android/data") || key.endsWith("/Android/obb")) continue
                runCatching { f.listFiles() }.getOrNull()?.forEach { stack.add(it) }
            } else if(f.isFile) {
                val kind=f.extension.uppercase(java.util.Locale.ROOT)
                if(kind !in setOf("APK","XAPK","APKS")) continue
                val info=if(kind=="APK") runCatching { c.packageManager.getPackageArchiveInfo(f.absolutePath,0) }.getOrNull() else null
                val label=info?.applicationInfo?.let { a -> runCatching { a.sourceDir=f.absolutePath; a.publicSourceDir=f.absolutePath; c.packageManager.getApplicationLabel(a).toString() }.getOrDefault("") } ?: ""
                results.add(FoundPackage(f.absolutePath,f.name,kind,f.length(),f.lastModified(),label,info?.packageName ?: "",info?.versionName ?: ""))
            }
            val now=android.os.SystemClock.elapsedRealtime()
            if(now-last>=500) { publish(results.toList()); last=now }
        }
        publish(results.toList())
    }
}
