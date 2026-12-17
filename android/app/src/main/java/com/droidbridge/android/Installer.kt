package com.droidbridge.android

import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.net.Uri
import android.os.Build
import android.provider.OpenableColumns
import kotlinx.coroutines.flow.MutableStateFlow
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.util.UUID
import java.util.zip.ZipFile

data class PackageSet(val name: String, val directory: File, val apks: List<File>)
data class Record(val name: String, val status: String, val detail: String, val time: Long)
object InstallState {
    val confirmation = MutableStateFlow<Intent?>(null)
    val revision = MutableStateFlow(0)
    val busy = MutableStateFlow(false)
    private fun prefs(c: Context) = c.getSharedPreferences("installer", Context.MODE_PRIVATE)
    fun records(c: Context): List<Record> {
        val a = JSONArray(prefs(c).getString("history", "[]") ?: "[]")
        return (0 until a.length()).map { i ->
            val x = a.getJSONObject(i)
            Record(x.getString("name"), x.getString("status"), x.getString("detail"), x.getLong("time"))
        }
    }
    @Synchronized fun record(c: Context, name: String, status: String, detail: String) {
        val a = JSONArray()
        a.put(JSONObject().put("name", name).put("status", status).put("detail", detail).put("time", System.currentTimeMillis()))
        records(c).take(499).forEach { a.put(JSONObject().put("name",it.name).put("status",it.status).put("detail",it.detail).put("time",it.time)) }
        prefs(c).edit().putString("history",a.toString()).commit()
        revision.value++
    }
}

class InstallResult : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val code = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)
        val name = intent.getStringExtra("packageLabel") ?: "Package"
        if (code == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            @Suppress("DEPRECATION")
            val confirmation = intent.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)
            if (confirmation != null) {
                InstallState.confirmation.value = confirmation
            } else {
                InstallState.record(context,name,"Failed","Android did not provide a confirmation screen")
                InstallState.busy.value = false
            }
            return
        }
        val message = intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE) ?: "Android status: $code"
        InstallState.record(context,name,if (code == PackageInstaller.STATUS_SUCCESS) "Success" else "Failed",message)
        InstallState.busy.value = false
    }
}

object Installer {
    private const val LIMIT = 4L * 1024 * 1024 * 1024
    private fun copyLimited(input: java.io.InputStream, output: java.io.OutputStream, limit: Long): Long {
        val buffer = ByteArray(65536)
        var total = 0L
        while (true) {
            val n = input.read(buffer)
            if (n < 0) break
            total += n
            require(total <= limit) { "Package exceeds the 4 GiB extraction limit" }
            output.write(buffer,0,n)
        }
        return total
    }
    fun load(context: Context, uri: Uri): PackageSet {
        val name = if (uri.scheme == "file") File(requireNotNull(uri.path)).name else context.contentResolver.query(uri,arrayOf(OpenableColumns.DISPLAY_NAME),null,null,null)?.use {
            if (it.moveToFirst()) it.getString(0) else null
        } ?: "package.apk"
        val dir = File(context.cacheDir,"packages/"+UUID.randomUUID()).apply { mkdirs() }
        try {
            val source = File(dir,"source")
            context.contentResolver.openInputStream(uri)?.use { input -> source.outputStream().use { copyLimited(input,it,LIMIT) } }
                ?: error("Cannot read selected file")
            val apks = mutableListOf<File>()
            when (name.substringAfterLast('.').lowercase()) {
                "apk" -> { val dest=File(dir,"package.apk"); check(source.renameTo(dest)); apks.add(dest) }
                "xapk","apks" -> {
                    ZipFile(source).use { zip ->
                        val entries = zip.entries().toList()
                        require(entries.none { it.name.endsWith(".obb",true) }) { "OBB archives are not supported on this edition" }
                        var total=0L
                        val names=mutableSetOf<String>()
                        entries.filter { !it.isDirectory && it.name.endsWith(".apk",true) }.forEach { entry ->
                            require(apks.size < 200) { "Too many APK entries" }
                            val leaf=entry.name.substringAfterLast('/').substringAfterLast('\\')
                            require(names.add(leaf)) { "Duplicate APK names; extract the correct variant manually" }
                            val dest=File(dir,leaf)
                            val crc=java.util.zip.CRC32()
                            zip.getInputStream(entry).use { input -> java.util.zip.CheckedInputStream(input,crc).use { checked ->
                                dest.outputStream().use { total += copyLimited(checked,it,LIMIT-total) }
                            } }
                            require(entry.crc == crc.value) { "CRC check failed: "+leaf }
                            apks.add(dest)
                        }
                    }
                    source.delete()
                }
                else -> error("Select an APK, XAPK or APKS file")
            }
            require(apks.isNotEmpty()) { "Archive contains no APKs" }
            return PackageSet(name,dir,apks.sortedBy { it.name })
        } catch (e: Exception) { dir.deleteRecursively(); throw e }
    }
    fun recommended(f: File): Boolean {
        val n=f.name.lowercase().replace('-','_')
        val abis=listOf("arm64_v8a","armeabi_v7a","x86_64","x86","armeabi")
        val abi=abis.firstOrNull { n.contains(it) }
        return abi==null || Build.SUPPORTED_ABIS.any { it.replace('-','_') == abi }
    }
    fun install(context: Context, set: PackageSet, files: List<File>) {
        require(files.isNotEmpty()) { "Select at least one APK" }
        require(context.packageManager.canRequestPackageInstalls()) { "Allow installs from this source in Android settings" }
        val installer=context.packageManager.packageInstaller
        val params=PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL)
        params.setSize(files.sumOf { it.length() })
        if (Build.VERSION.SDK_INT >= 31) params.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_REQUIRED)
        val id=installer.createSession(params)
        try {
            installer.openSession(id).use { session ->
                files.forEachIndexed { i,f ->
                    f.inputStream().use { input -> session.openWrite("part_$i.apk",0,f.length()).use { out -> input.copyTo(out); session.fsync(out) } }
                }
                val callback=Intent(context,InstallResult::class.java).putExtra("packageLabel",set.name)
                val flags=PendingIntent.FLAG_UPDATE_CURRENT or (if (Build.VERSION.SDK_INT>=31) PendingIntent.FLAG_MUTABLE else 0)
                session.commit(PendingIntent.getBroadcast(context,id,callback,flags).intentSender)
            }
        } catch (e: Exception) { runCatching { installer.abandonSession(id) }; throw e }
    }
}
