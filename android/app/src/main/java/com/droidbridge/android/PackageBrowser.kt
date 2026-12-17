package com.droidbridge.android

import android.Manifest
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import java.text.DateFormat
import java.util.Date

@Composable
fun PackageBrowser(activity: MainActivity,busy:Boolean,onOpen:(FoundPackage)->Unit) {
    var permitted by remember { mutableStateOf(Discovery.permitted(activity)) }
    var files by remember { mutableStateOf(emptyList<FoundPackage>()) }
    var query by remember { mutableStateOf("") }
    var filter by remember { mutableStateOf("All") }
    var sort by remember { mutableStateOf("Newest") }
    var menu by remember { mutableStateOf(false) }
    var scan by remember { mutableIntStateOf(0) }
    var scanning by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    val permission=rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { permitted=Discovery.permitted(activity) }
    val settings=rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { permitted=Discovery.permitted(activity) }
    LaunchedEffect(permitted,scan) {
        if(permitted) {
            while(true) {
                scanning=true; error=""
                try {
                    withContext(Dispatchers.IO) {
                        Discovery.scan(activity) { snapshot -> withContext(Dispatchers.Main) { files=snapshot } }
                    }
                } catch(e:kotlinx.coroutines.CancellationException) { throw e }
                catch(e:Exception) { error=e.message ?: "Scan failed" }
                finally { scanning=false }
                delay(30000)
                permitted=Discovery.permitted(activity)
                if(!permitted) break
            }
        } else files=emptyList()
    }
    val shown=remember(files,query,filter,sort) {
        val filtered=files.filter { (filter=="All" || it.kind==filter) && (it.path.contains(query,true) || it.label.contains(query,true) || it.packageId.contains(query,true)) }
        when(sort) {
            "Name" -> filtered.sortedBy { (it.label.ifBlank { it.name }).lowercase() }
            "Size" -> filtered.sortedByDescending { it.bytes }
            "Format" -> filtered.sortedBy { it.kind }
            else -> filtered.sortedByDescending { it.modified }
        }
    }
    Text("Package discovery",fontSize=21.sp,fontWeight=FontWeight.SemiBold)
    if(!permitted) {
        Spacer(Modifier.height(12.dp))
        Text("Allow storage access to find APK, XAPK and APKS files on shared storage and accessible SD cards. Private app folders remain restricted.")
        Button(onClick={
            if(Build.VERSION.SDK_INT>=30) {
                try { settings.launch(Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,Uri.parse("package:"+activity.packageName))) }
                catch(e:Exception) { settings.launch(Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION)) }
            } else permission.launch(Manifest.permission.READ_EXTERNAL_STORAGE)
        }) { Text("Allow storage access") }
        Text("You can still choose individual files from Install without this permission.")
    } else {
        OutlinedTextField(query,{query=it},label={Text("Search packages")},singleLine=true,modifier=Modifier.fillMaxWidth())
        Row(horizontalArrangement=Arrangement.spacedBy(4.dp)) {
            listOf("All","APK","XAPK","APKS").forEach { f -> FilterChip(selected=filter==f,onClick={filter=f},label={Text(f)}) }
        }
        Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceBetween) {
            Text("${shown.size} / ${files.size} packages",fontSize=12.sp)
            Box {
                TextButton(onClick={menu=true}) { Text(sort+" ▾") }
                DropdownMenu(expanded=menu,onDismissRequest={menu=false}) {
                    listOf("Newest","Name","Size","Format").forEach { s -> DropdownMenuItem(text={Text(s)},onClick={sort=s;menu=false}) }
                }
            }
            TextButton(onClick={scan++}) { Text("Scan again") }
        }
        if(scanning) LinearProgressIndicator(Modifier.fillMaxWidth())
        if(error.isNotBlank()) Text(error,color=MaterialTheme.colorScheme.error)
        if(shown.isEmpty()&&!scanning) Text("No matching packages found.")
        LazyColumn(verticalArrangement=Arrangement.spacedBy(8.dp),contentPadding=PaddingValues(bottom=12.dp)) {
            items(shown,key={it.path}) { f ->
                OutlinedCard(Modifier.fillMaxWidth().clickable(enabled=!busy) { onOpen(f) }) {
                    Column(Modifier.padding(12.dp),verticalArrangement=Arrangement.spacedBy(4.dp)) {
                        Text(f.label.ifBlank { f.name },fontWeight=FontWeight.SemiBold)
                        if(f.label.isNotBlank()) Text(f.name,fontSize=12.sp)
                        Text(f.kind+" · "+android.text.format.Formatter.formatFileSize(activity,f.bytes)+(if(f.version.isNotBlank()) " · v"+f.version else ""),fontSize=12.sp)
                        if(f.packageId.isNotBlank()) Text(f.packageId,fontSize=12.sp)
                        Text(f.path,fontSize=11.sp,color=MaterialTheme.colorScheme.onSurfaceVariant)
                        Text(DateFormat.getDateTimeInstance().format(Date(f.modified)),fontSize=11.sp)
                    }
                }
            }
        }
    }
}
