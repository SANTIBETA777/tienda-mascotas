param(
    [Parameter(Mandatory = $true)]
    [string]$Workspace,
    [Parameter(Mandatory = $true)]
    [string]$Bucket,
    [Parameter(Mandatory = $true)]
    [string]$Region,
    [ValidatePattern('^backblaze-b2-[a-f0-9]{16}$')]
    [string]$Candidate,
    [string]$SshConfig
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()

$worker = Join-Path $PSScriptRoot 'backblaze-verify.php'
$Workspace = (Resolve-Path -LiteralPath $Workspace).ProviderPath
$evidence = Join-Path $Workspace 'evidence.json'
if ($Bucket -cnotmatch '^[a-z0-9][a-z0-9-]{4,61}[a-z0-9]$' -or
    $Region -cnotmatch '^[a-z]{2}-[a-z]+-[0-9]{3}$' -or
    $Workspace -match '"' -or (Test-Path -LiteralPath $evidence)) {
    throw 'La verificación requiere un destino válido, un respaldo sintético y un espacio local nuevo.'
}

if ($Candidate) {
    if ($Bucket -cne 'tienda-mascotas-santibeta-backups' -or $Region -cne 'us-east-005' -or !$SshConfig) {
        throw 'La preparación requiere el bucket autorizado y la configuración SSH fijada.'
    }
    $SshConfig = (Resolve-Path -LiteralPath $SshConfig).ProviderPath
    if ($SshConfig -match '"') { throw 'Ruta de configuración SSH inválida.' }
    $executable = Join-Path $env:WINDIR 'System32/OpenSSH/ssh.exe'
    $remote = '/home/tienda-mascotas-santibeta/tienda-mascotas/shared/.prepare-{0}/probe.php' -f $Candidate
    $arguments = '-F "{0}" -o BatchMode=yes -o StrictHostKeyChecking=yes -o HostKeyAlgorithms=ssh-ed25519 -o ConnectTimeout=10 -T tienda-mascotas-alwaysdata php "{1}"' -f $SshConfig, $remote
} else {
    if (!(Test-Path -LiteralPath (Join-Path $Workspace 'synthetic.sql.gz.age')) -or
        (Test-Path -LiteralPath (Join-Path $Workspace 'downloaded.sql.gz.age'))) {
        throw 'La verificación requiere el respaldo sintético original y un espacio local nuevo.'
    }
    $executable = (Get-Command php -CommandType Application).Source
    $arguments = '-d display_errors=0 -d log_errors=0 "{0}" "{1}" "{2}" "{3}"' -f $worker, $Workspace, $Bucket, $Region
}

$form = New-Object Windows.Forms.Form
$form.Text = if ($Candidate) {
    'Tienda de Mascotas - Preparacion privada de Backblaze B2'
} else {
    'Tienda de Mascotas - Verificacion privada de Backblaze B2'
}
$form.ClientSize = [Drawing.Size]::new(545, 224)
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false

function Add-Label([string]$Text, [int]$Y) {
    $label = New-Object Windows.Forms.Label
    $label.Text = $Text
    $label.Location = [Drawing.Point]::new(20, $Y)
    $label.AutoSize = $true
    $form.Controls.Add($label)
}

function Add-SecretField([int]$Y) {
    $field = New-Object Windows.Forms.TextBox
    $field.Location = [Drawing.Point]::new(20, $Y)
    $field.Size = [Drawing.Size]::new(375, 24)
    $field.UseSystemPasswordChar = $true
    $field.ShortcutsEnabled = $false
    $field.MaxLength = 256
    $form.Controls.Add($field)
    return $field
}

function Add-Button([string]$Text, [int]$X, [int]$Y, [int]$Width) {
    $button = New-Object Windows.Forms.Button
    $button.Text = $Text
    $button.Location = [Drawing.Point]::new($X, $Y)
    $button.Size = [Drawing.Size]::new($Width, 27)
    $form.Controls.Add($button)
    return $button
}

Add-Label 'Key ID' 17
$id = Add-SecretField 37
$pasteId = Add-Button 'Pegar Key ID' 408 34 116

Add-Label 'Application Key' 70
$key = Add-SecretField 91
$pasteKey = Add-Button 'Pegar App Key' 408 88 116

$send = Add-Button 'Confirmar y verificar' 20 130 155
$close = Add-Button 'Cerrar' 184 130 85
$form.AcceptButton = $send

$status = New-Object Windows.Forms.Label
$status.Location = [Drawing.Point]::new(20, 173)
$status.Size = [Drawing.Size]::new(505, 39)
$status.Text = 'Introduce las dos credenciales de prueba. Los campos permanecen ocultos.'
$form.Controls.Add($status)

$state = @{ Process = $null; Output = $null; Errors = $null }
$timer = New-Object Windows.Forms.Timer
$timer.Interval = 300

function Paste-Into([Windows.Forms.TextBox]$Field) {
    try {
        if (![Windows.Forms.Clipboard]::ContainsText()) {
            $status.Text = 'El portapapeles no contiene texto.'
            return
        }
        $value = [Windows.Forms.Clipboard]::GetText().Trim()
        if ($value -cnotmatch '^[A-Za-z0-9_+.=/\-]{8,256}$') {
            $status.Text = 'El formato de la credencial no es válido.'
            return
        }
        $Field.Text = $value
        [Windows.Forms.Clipboard]::Clear()
        $status.Text = 'Credencial pegada. Se limpió el portapapeles actual.'
        $Field.Focus() | Out-Null
    } catch {
        $status.Text = 'No se pudo leer el portapapeles. Puedes escribir en el campo.'
    } finally {
        $value = $null
    }
}

$pasteId.Add_Click({ Paste-Into $id })
$pasteKey.Add_Click({ Paste-Into $key })
$close.Add_Click({ $form.Close() })
$form.Add_FormClosing({
    param($sender, $eventArgs)
    if ($null -ne $state.Process) {
        $eventArgs.Cancel = $true
        $status.Text = 'Espera a que termine la verificación y la limpieza de los objetos.'
    }
})

$send.Add_Click({
    if ($id.Text.Trim() -cnotmatch '^[A-Za-z0-9_+.=/\-]{8,256}$' -or
        $key.Text.Trim() -cnotmatch '^[A-Za-z0-9_+.=/\-]{8,256}$') {
        $status.Text = 'Comprueba el formato de ambos campos antes de confirmar.'
        return
    }

    $process = New-Object Diagnostics.Process
    try {
        $settings = New-Object Diagnostics.ProcessStartInfo
        $settings.FileName = $executable
        $settings.Arguments = $arguments
        $settings.UseShellExecute = $false
        $settings.CreateNoWindow = $true
        $settings.RedirectStandardInput = $true
        $settings.RedirectStandardOutput = $true
        $settings.RedirectStandardError = $true
        @($settings.EnvironmentVariables.Keys) | Where-Object {
            $_ -match '^(B2_|AWS_|SENTRY_|BETTER_STACK_|DB_)'
        } | ForEach-Object { $settings.EnvironmentVariables.Remove($_) }
        $settings.EnvironmentVariables['APP_ENV'] = 'testing'
        $settings.EnvironmentVariables['B2_BACKUP_ENABLED'] = 'false'
        $settings.EnvironmentVariables['FILESYSTEM_DISK'] = 'local'
        $settings.EnvironmentVariables['XDEBUG_MODE'] = 'off'
        $process.StartInfo = $settings
        if (!$process.Start()) { throw 'No se inició el verificador.' }
        $state.Process = $process
        $state.Output = $process.StandardOutput.ReadToEndAsync()
        $state.Errors = $process.StandardError.ReadToEndAsync()
        $secretInput = @{ id = $id.Text.Trim(); key = $key.Text.Trim() } | ConvertTo-Json -Compress
        $process.StandardInput.WriteLine($secretInput)
        $process.StandardInput.Close()
        foreach ($control in $id,$key,$pasteId,$pasteKey,$send,$close) { $control.Enabled = $false }
        $status.Text = 'Verificando por HTTPS. La ventana se puede cerrar al finalizar.'
        $timer.Start()
    } catch {
        if ($null -ne $state.Process) {
            $process.StandardInput.Close()
            $timer.Start()
        } else {
            $process.Dispose()
        }
        $status.Text = 'No se pudo iniciar la verificación privada.'
    } finally {
        $id.Clear()
        $key.Clear()
        $secretInput = $null
    }
})

$timer.Add_Tick({
    if ($null -eq $state.Process -or !$state.Process.HasExited) { return }
    $timer.Stop()
    try {
        $result = $state.Output.GetAwaiter().GetResult() | ConvertFrom-Json
        $null = $state.Errors.GetAwaiter().GetResult()
        if ($null -eq $result.ok) { throw 'La verificación no generó evidencia.' }
        [IO.File]::WriteAllText($evidence, ($result | ConvertTo-Json -Depth 9), [Text.UTF8Encoding]::new($false))
        if ($state.Process.ExitCode -eq 0 -and $result.ok -eq $true) {
            if ($Candidate -and $result.private_saved -eq $true) {
                $status.Text = 'Escritura verificada. Las credenciales quedaron en el candidato inactivo. Puedes cerrar.'
            } else {
                $status.Text = 'Verificación B2 completada. Puedes cerrar esta ventana.'
            }
        } else {
            $status.Text = 'Verificación incompleta. Puedes cerrar la ventana. El informe no contiene credenciales.'
        }
    } catch {
        $status.Text = 'No se pudo registrar el resultado de la verificación.'
        [IO.File]::WriteAllText($evidence, '{"ok":false,"stage":"resultado"}')
    } finally {
        $state.Process.Dispose()
        $state.Process = $null
        $state.Output = $null
        $state.Errors = $null
        $close.Enabled = $true
    }
})

try {
    [void]$form.ShowDialog()
} finally {
    $id.Clear()
    $key.Clear()
    $timer.Dispose()
    $form.Dispose()
}
