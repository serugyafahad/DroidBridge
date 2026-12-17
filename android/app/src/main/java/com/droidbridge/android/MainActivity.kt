package com.droidbridge.android

import android.content.Intent
import android.content.Context
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.content.pm.ApplicationInfo
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.text.DateFormat
import java.util.Date
import java.io.File
import java.util.zip.ZipOutputStream
import java.util.zip.ZipEntry

private val sky = Color(0xFF49C9F5)
private val light = lightColorScheme(primary=Color(0xFF087FA5), onPrimary=Color.White, background=Color(0xFFF5F8FC), surface=Color.White, onSurface=Color(0xFF182C3C), surfaceVariant=Color(0xFFEAF1F7), onSurfaceVariant=Color(0xFF627B8C), outline=Color(0xFFCEDCE7))
private val dark = darkColorScheme(primary=sky,onPrimary=Color(0xFF102633),background=Color(0xFF101923),surface=Color(0xFF142230),onSurface=Color(0xFFEAF3FA),surfaceVariant=Color(0xFF1B2C3B),onSurfaceVariant=Color(0xFF91A7B9),outline=Color(0xFF30485A))

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { DroidBridge(this) }
    }
}

@Composable
private fun Panel(content: @Composable ColumnScope.() -> Unit) {
    Surface(modifier=Modifier.fillMaxWidth(), shape=RoundedCornerShape(12.dp), color=MaterialTheme.colorScheme.surface, border=androidx.compose.foundation.BorderStroke(1.dp,MaterialTheme.colorScheme.outline)) {
        Column(Modifier.padding(14.dp),verticalArrangement=Arrangement.spacedBy(8.dp),content=content)
    }
}
@Composable
private fun Action(label: String, enabled: Boolean = true, primary: Boolean = false, onClick: () -> Unit) {
    if(primary) Button(onClick=onClick,enabled=enabled,shape=RoundedCornerShape(9.dp),contentPadding=PaddingValues(horizontal=16.dp,vertical=8.dp)) { Text(label) }
    else OutlinedButton(onClick=onClick,enabled=enabled,shape=RoundedCornerShape(9.dp),contentPadding=PaddingValues(horizontal=13.dp,vertical=8.dp)) { Text(label) }
}

@Composable
private fun DroidBridge(activity: MainActivity) {
    val prefs=remember { activity.getSharedPreferences("appearance",Context.MODE_PRIVATE) }
    var theme by remember { mutableStateOf(prefs.getString("theme","System") ?: "System") }
    val isDark=theme=="Dark" || (theme=="System" && isSystemInDarkTheme())
    var welcome by remember { mutableStateOf(true) }
    LaunchedEffect(Unit) { delay(4000); welcome=false }
    val scope=rememberCoroutineScope()
    var page by remember { mutableStateOf("Install") }
    var set by remember { mutableStateOf<PackageSet?>(null) }
    var selected by remember { mutableStateOf<Set<File>>(emptySet()) }
    var busyLocal by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("Select a local APK, XAPK or APKS file.") }
    var completed by remember { mutableStateOf(false) }
    val busyInstall by InstallState.busy.collectAsState()
    val revision by InstallState.revision.collectAsState()
    val confirmation by InstallState.confirmation.collectAsState()
    val busy=busyLocal || busyInstall
    val records=remember(revision) { InstallState.records(activity) }
    var lastRevision by remember { mutableIntStateOf(revision) }
    LaunchedEffect(revision) {
        if(revision != lastRevision) {
            val record=records.firstOrNull()
            if(record!=null) { message=record.status+": "+record.detail; completed=record.status=="Success" && record.name==set?.name }
            lastRevision=revision
        }
    }
    LaunchedEffect(confirmation) {
        confirmation?.let {
            InstallState.confirmation.value=null
            try { activity.startActivity(it) } catch(e:Exception) {
                InstallState.record(activity,set?.name ?: "Package","Failed","Could not open Android confirmation: "+e.message)
                InstallState.busy.value=false
            }
        }
    }
    fun loadPackage(uri: Uri) {
        if(!busy) {
            page="Install"
            busyLocal=true; completed=false; message="Reading and validating package…"
            scope.launch {
                try {
                    val previous=set
                    val result=withContext(Dispatchers.IO) { Installer.load(activity,uri).also { previous?.directory?.deleteRecursively() } }
                    set=result; selected=result.apks.filter { Installer.recommended(it) }.toSet()
                    message="Review the selected APKs before installation. ABI suggestions are filename-based."
                } catch(e:Exception) { message=e.message ?: "Cannot read package"; InstallState.record(activity,"File selection","Failed",message) }
                finally { busyLocal=false }
            }
        }
    }
    val picker=rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri -> if(uri!=null) loadPackage(uri) }
    var backupApp by remember { mutableStateOf<ApplicationInfo?>(null) }
    val backupPicker=rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/zip")) { uri ->
        val app=backupApp
        if(uri!=null && app!=null) {
            busyLocal=true
            scope.launch {
                try {
                    withContext(Dispatchers.IO) {
                        activity.contentResolver.openOutputStream(uri)?.use { output ->
                            ZipOutputStream(output).use { zip ->
                                (listOf(app.sourceDir)+app.splitSourceDirs.orEmpty().toList()).forEachIndexed { i,path ->
                                    zip.putNextEntry(ZipEntry(if(i==0) "base.apk" else File(path).name))
                                    File(path).inputStream().use { it.copyTo(zip) }; zip.closeEntry()
                                }
                            }
                        } ?: error("Cannot open backup destination")
                    }
                    InstallState.record(activity,app.packageName,"Success","APK-only backup saved")
                } catch(e:Exception) { InstallState.record(activity,app.packageName,"Failed",e.message ?: "Backup failed") }
                finally { busyLocal=false; backupApp=null }
            }
        }
    }
    MaterialTheme(colorScheme=if(isDark) dark else light) {
        if(welcome) {
            Box(Modifier.fillMaxSize().background(Color(0xFF101923)),contentAlignment=Alignment.Center) {
                Column(horizontalAlignment=Alignment.CenterHorizontally,verticalArrangement=Arrangement.spacedBy(14.dp)) {
                    Image(painterResource(R.drawable.droidbridge),null,Modifier.size(96.dp))
                    Text("DroidBridge",fontSize=36.sp,fontWeight=FontWeight.Bold,color=sky)
                    Text("Your Android package workspace",color=Color(0xFFEAF3FA))
                    LinearProgressIndicator(modifier=Modifier.width(150.dp),color=sky,trackColor=Color(0xFF30485A))
                    Text("Native Android edition",color=Color(0xFF91A7B9),fontSize=12.sp)
                }
            }
        } else {
            Scaffold(containerColor=MaterialTheme.colorScheme.background,
                bottomBar={ NavigationBar(containerColor=MaterialTheme.colorScheme.surface) {
                    listOf("Install" to "↓","Packages" to "▤","Apps" to "▦","History" to "◷","Settings" to "⚙").forEach { (name,symbol) ->
                        NavigationBarItem(selected=page==name,onClick={page=name},icon={Text(symbol,fontSize=22.sp)},label={Text(name)})
                    }
                } }
            ) { padding ->
                Column(Modifier.fillMaxSize().padding(padding).padding(horizontal=16.dp)) {
                    Row(Modifier.fillMaxWidth().padding(vertical=12.dp),verticalAlignment=Alignment.CenterVertically,horizontalArrangement=Arrangement.spacedBy(10.dp)) {
                        Image(painterResource(R.drawable.droidbridge),null,Modifier.size(38.dp))
                        Column(Modifier.weight(1f)) {
                            Text("DroidBridge",fontSize=23.sp,fontWeight=FontWeight.Bold)
                            Text("Android package manager",fontSize=12.sp,color=MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Text("0.2.0",fontSize=12.sp,color=MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    if(busy) LinearProgressIndicator(Modifier.fillMaxWidth())
                    when(page) {
                        "Install" -> LazyColumn(verticalArrangement=Arrangement.spacedBy(10.dp),contentPadding=PaddingValues(bottom=16.dp)) {
                            item {
                                Text("Package installer",fontSize=21.sp,fontWeight=FontWeight.SemiBold)
                                Spacer(Modifier.height(8.dp))
                                Panel {
                                    Text("APK  •  XAPK  •  APKS",fontWeight=FontWeight.SemiBold)
                                    Text("Install directly on this device. No ADB or root required.")
                                    Action("Choose package",!busy,true) { picker.launch(arrayOf("*/*")) }
                                    Text(message,color=MaterialTheme.colorScheme.onSurfaceVariant)
                                }
                            }
                            set?.let { current ->
                                item {
                                    Panel {
                                        Text(current.name,fontWeight=FontWeight.SemiBold)
                                        Text("${selected.size} of ${current.apks.size} APKs selected",fontSize=12.sp)
                                        Text("Review splits; multiple variants, language and density splits may require manual selection.",fontSize=12.sp)
                                    }
                                }
                                items(current.apks) { f ->
                                    Panel {
                                        Row(verticalAlignment=Alignment.CenterVertically) {
                                            Checkbox(checked=f in selected,enabled=!busy,onCheckedChange={checked -> selected=if(checked) selected+f else selected-f; completed=false})
                                            Column {
                                                Text(f.name)
                                                Text("${f.length()/1024} KiB",fontSize=12.sp,color=MaterialTheme.colorScheme.onSurfaceVariant)
                                            }
                                        }
                                    }
                                }
                                item {
                                    Action(if(completed) "Installed" else "Install selected",!busy && !completed && selected.isNotEmpty(),true) {
                                        if(!activity.packageManager.canRequestPackageInstalls()) {
                                            message="Enable Allow from this source, then return and tap Install selected."
                                            activity.startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:"+activity.packageName)))
                                        } else {
                                            busyLocal=true; InstallState.busy.value=true; message="Preparing Android installation…"
                                            scope.launch {
                                                try { withContext(Dispatchers.IO) { Installer.install(activity,current,selected.toList()) }; message="Waiting for Android confirmation or result…" }
                                                catch(e:Exception) { InstallState.record(activity,current.name,"Failed",e.message ?: "Installation failed"); InstallState.busy.value=false }
                                                finally { busyLocal=false }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                        "Packages" -> PackageBrowser(activity,busy) { file -> loadPackage(Uri.fromFile(File(file.path))) }
                        "History" -> {
                            var filter by remember { mutableStateOf("All") }
                            var query by remember { mutableStateOf("") }
                            var expanded by remember(filter,query,revision) { mutableStateOf<Long?>(null) }
                            Text("Operation history",fontSize=21.sp,fontWeight=FontWeight.SemiBold)
                            OutlinedTextField(value=query,onValueChange={query=it},label={Text("Search history")},singleLine=true,modifier=Modifier.fillMaxWidth())
                            Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) {
                                listOf("All","Success","Failed").forEach { f -> FilterChip(selected=filter==f,onClick={filter=f},label={Text(f)}) }
                            }
                            LazyColumn(verticalArrangement=Arrangement.spacedBy(8.dp)) {
                                val shown=records.filter { (filter=="All" || it.status==filter) && (it.name.contains(query,true) || it.detail.contains(query,true)) }
                                if(shown.isEmpty()) item { Text("No matching operations.") }
                                items(shown) { record ->
                                    Panel {
                                        Row(Modifier.fillMaxWidth().clickable { expanded=if(expanded==record.time) null else record.time },verticalAlignment=Alignment.CenterVertically,horizontalArrangement=Arrangement.spacedBy(10.dp)) {
                                            Text(if(record.status=="Success") "✓" else "✕",fontSize=24.sp,color=if(record.status=="Success") Color(0xFF259B62) else Color(0xFFD84555))
                                            Column(Modifier.weight(1f)) {
                                                Text(record.name,fontWeight=FontWeight.Medium)
                                                Text(DateFormat.getDateTimeInstance().format(Date(record.time)),fontSize=12.sp,color=MaterialTheme.colorScheme.onSurfaceVariant)
                                            }
                                            Text(if(expanded==record.time) "⌃" else "⌄")
                                        }
                                        if(expanded==record.time) { HorizontalDivider(); Text(record.status,fontWeight=FontWeight.SemiBold); Text(record.detail) }
                                    }
                                }
                            }
                        }
                        "Apps" -> {
                            var query by remember { mutableStateOf("") }
                            var apps by remember { mutableStateOf<List<ApplicationInfo>>(emptyList()) }
                            LaunchedEffect(page,revision) { apps=withContext(Dispatchers.IO) {
                                @Suppress("DEPRECATION")
                                activity.packageManager.getInstalledApplications(0).filter { it.flags and ApplicationInfo.FLAG_SYSTEM == 0 }.sortedBy { activity.packageManager.getApplicationLabel(it).toString().lowercase() }
                            } }
                            Text("Installed applications",fontSize=21.sp,fontWeight=FontWeight.SemiBold)
                            OutlinedTextField(value=query,onValueChange={query=it},label={Text("Search applications")},singleLine=true,modifier=Modifier.fillMaxWidth())
                            LazyColumn(verticalArrangement=Arrangement.spacedBy(8.dp),contentPadding=PaddingValues(vertical=8.dp)) {
                                items(apps.filter { it.packageName.contains(query,true) || activity.packageManager.getApplicationLabel(it).contains(query,true) }) { app ->
                                    Panel {
                                        Text(activity.packageManager.getApplicationLabel(app).toString(),fontWeight=FontWeight.SemiBold)
                                        Text(app.packageName,fontSize=12.sp)
                                        Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) {
                                            Action("Backup",!busy) { backupApp=app; backupPicker.launch(app.packageName+".apks") }
                                            Action("App info",!busy) { activity.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,Uri.parse("package:"+app.packageName))) }
                                        }
                                    }
                                }
                            }
                        }
                        else -> LazyColumn(verticalArrangement=Arrangement.spacedBy(10.dp)) {
                            item {
                                Text("Appearance & settings",fontSize=21.sp,fontWeight=FontWeight.SemiBold)
                                Spacer(Modifier.height(8.dp))
                                Panel {
                                    Text("Theme",fontWeight=FontWeight.SemiBold)
                                    Row(horizontalArrangement=Arrangement.spacedBy(5.dp)) {
                                        listOf("System","Light","Dark").forEach { t -> FilterChip(selected=theme==t,onClick={theme=t;prefs.edit().putString("theme",t).apply()},label={Text(t)}) }
                                    }
                                    Text("Sky-blue accent · DroidBridge design")
                                }
                            }
                            item { Panel {
                                Text("Device information",fontWeight=FontWeight.SemiBold)
                                Text(android.os.Build.MANUFACTURER+" "+android.os.Build.MODEL)
                                Text("Android "+android.os.Build.VERSION.RELEASE+" · API "+android.os.Build.VERSION.SDK_INT)
                                Text("ABI: "+android.os.Build.SUPPORTED_ABIS.joinToString())
                                Text("Density: "+activity.resources.displayMetrics.densityDpi+" dpi")
                            } }
                            item { Panel {
                                Text("Updates",fontWeight=FontWeight.SemiBold)
                                Text("Android preview builds are separate from Windows releases.")
                                Action("Android downloads") { activity.startActivity(Intent(Intent.ACTION_VIEW,Uri.parse("https://github.com/serugyafahad/DroidBridge/releases/tag/android-v0.2.0"))) }
                            } }
                            item { Panel {
                                Text("Offline installation",fontWeight=FontWeight.SemiBold)
                                Text("Local package operations work without an internet connection. Android verifies signatures and compatibility. OBB archives and automatic multi-variant resolution are not supported.")
                            } }
                        }
                    }
                }
            }
        }
    }
}
