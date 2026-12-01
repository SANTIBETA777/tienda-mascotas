param(
    [switch]$SelfTest,
    [string]$Candidate,
    [string]$Base = 'sentry-d7b566023eca2480b4308f24b1353ac58cc37368',
    [string]$Endpoint = 'https://s2858137.us-west-2a.betterstackdata.com',
    [string]$SshConfig = "$env:USERPROFILE/.ssh/tienda-mascotas-alwaysdata/config"
)

$ErrorActionPreference = 'Stop'
$tokenPattern = '\A[A-Za-z0-9._~+/-]{1,256}={0,4}\z'
$hostPattern = '\Ahttps://s[0-9]+\.[a-z0-9-]+(?:\.[a-z0-9-]+)*\.betterstackdata\.com/?\z'
if (!$SelfTest -and ($Candidate -cnotmatch '\Abetter-stack-[a-f0-9]{40}\z' -or
    $Base -cnotmatch '\Asentry-[a-f0-9]{40}\z' -or $Endpoint -notmatch $hostPattern -or
    !(Test-Path -LiteralPath $SshConfig -PathType Leaf) -or $SshConfig.Contains('"'))) {
    throw 'Se requiere un candidato preparado y la configuración SSH con huella verificada.'
}

$serverCode = @'
$phase = 'CANDIDATO';
try {
    [$script, $code, $candidate, $base, $url] = $argv;
    if (!preg_match('/\Abetter-stack-[a-f0-9]{40}\z/', $candidate)
        || !preg_match('/\Asentry-[a-f0-9]{40}\z/', $base)
        || !preg_match('~\Ahttps://s[0-9]+\.[a-z0-9-]+(?:\.[a-z0-9-]+)*\.betterstackdata\.com/?\z~i', $url)) {
        throw new RuntimeException();
    }
    $root = '/home/tienda-mascotas-santibeta/tienda-mascotas';
    $previous = $root.'/releases/'.$base;
    $release = $root.'/releases/'.$candidate;
    $target = $root.'/shared/.env.'.$candidate;
    if (realpath($root.'/current') !== $previous || readlink($release.'/.env') !== $target) {
        throw new RuntimeException();
    }
    require $release.'/vendor/autoload.php';
    $phase = 'FORMATO';
    $token = base64_decode(trim((string) stream_get_contents(STDIN, 1024)), true);
    if (!is_string($token) || !preg_match('~\A[A-Za-z0-9._\x7e+/-]{1,256}={0,4}\z~', $token)) {
        throw new RuntimeException();
    }
    $phase = 'ENTORNO';
    $oldText = file_get_contents($previous.'/.env');
    $old = Dotenv\Dotenv::parse($oldText);
    if (($old['APP_ENV'] ?? '') !== 'production' || ($old['APP_DEBUG'] ?? '') !== 'false'
        || empty($old['APP_KEY']) || empty($old['SENTRY_LARAVEL_DSN'])) {
        throw new RuntimeException();
    }
    $newText = preg_replace('~^[ \t]*(?:export[ \t]+)?(?:BETTER_STACK_LOGS_URL|BETTER_STACK_SOURCE_TOKEN)[ \t]*=[^\r\n]*(?:\r?\n|\z)~m', '', $oldText);
    $newText = rtrim($newText, "\r\n")."\nBETTER_STACK_LOGS_URL=\"".$url."\"\nBETTER_STACK_SOURCE_TOKEN=\"".$token."\"\n";
    $expected = Dotenv\Dotenv::parse($newText);
    $preserved = $expected;
    unset($old['BETTER_STACK_LOGS_URL'], $old['BETTER_STACK_SOURCE_TOKEN'], $preserved['BETTER_STACK_LOGS_URL'], $preserved['BETTER_STACK_SOURCE_TOKEN']);
    if ($old !== $preserved || $expected['BETTER_STACK_SOURCE_TOKEN'] !== $token || $expected['BETTER_STACK_LOGS_URL'] !== $url) {
        throw new RuntimeException();
    }
    $lock = fopen($root.'/shared/deploy.lock', 'c');
    if (!$lock || !flock($lock, LOCK_EX)) {
        throw new RuntimeException();
    }
    clearstatcache(true, $root.'/current');
    if (realpath($root.'/current') !== $previous || is_link($target)) {
        throw new RuntimeException();
    }
    if (!file_exists($target)) {
        umask(0077);
        $temp = tempnam(dirname($target), '.better-stack-');
        if ($temp === false) {
            throw new RuntimeException();
        }
        try {
            if (!chmod($temp, 0600) || file_put_contents($temp, $newText, LOCK_EX) !== strlen($newText) || !@link($temp, $target)) {
                throw new RuntimeException();
            }
        } finally {
            unlink($temp);
        }
    }
    clearstatcache(true, $target);
    if ((fileperms($target) & 0777) !== 0600 || Dotenv\Dotenv::parse(file_get_contents($target)) !== $expected) {
        throw new RuntimeException();
    }
    echo "GUARDADO\n";
} catch (Throwable) {
    echo $phase."\n";
    exit(1);
}
'@

function Send-PrivateToken {
    param([string]$Token)

    $program = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($serverCode))
    $remote = "php -d zend.exception_ignore_args=1 -d display_errors=0 -d log_errors=0 -r 'eval(base64_decode(" + '$argv[1]' + ", true));' $program $Candidate $Base $Endpoint"
    $info = [Diagnostics.ProcessStartInfo]::new()
    $info.FileName = Join-Path $env:WINDIR 'System32/OpenSSH/ssh.exe'
    $info.Arguments = '-F "' + $SshConfig + '" -o StrictHostKeyChecking=yes -o HostKeyAlgorithms=ssh-ed25519 -o BatchMode=yes -T tienda-mascotas-alwaysdata "' + $remote + '"'
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $process = [Diagnostics.Process]::Start($info)
    $bytes = $null
    try {
        $output = $process.StandardOutput.ReadToEndAsync()
        $errors = $process.StandardError.ReadToEndAsync()
        $bytes = [Text.Encoding]::ASCII.GetBytes([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Token)) + [char]10)
        $process.StandardInput.BaseStream.Write($bytes, 0, $bytes.Length)
        $process.StandardInput.Close()
        if (!$process.WaitForExit(20000)) {
            $process.Kill()
            return 'SSH'
        }
        $reply = $output.GetAwaiter().GetResult().Trim()
        [void]$errors.GetAwaiter().GetResult()
        if ($process.ExitCode -eq 0 -and $reply -ceq 'GUARDADO') { return $reply }
        if ($reply -cin @('CANDIDATO', 'FORMATO', 'ENTORNO')) { return $reply }
        return 'SSH'
    } finally {
        if ($bytes) { [Array]::Clear($bytes, 0, $bytes.Length) }
        $process.Dispose()
    }
}

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$form = [Windows.Forms.Form]::new()
$form.Text = 'Tienda de Mascotas - Source Token de Better Stack'
$form.ClientSize = [Drawing.Size]::new(480, 205)
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false

$label = [Windows.Forms.Label]::new()
$label.Text = 'Source Token de tienda-mascotas-api'
$label.SetBounds(22, 22, 436, 24)
$field = [Windows.Forms.TextBox]::new()
$field.SetBounds(22, 52, 436, 27)
$field.UseSystemPasswordChar = $true
$field.ShortcutsEnabled = $false
$field.MaxLength = 260
$field.AccessibleName = 'Source Token. Campo oculto.'
$paste = [Windows.Forms.Button]::new()
$paste.Text = 'Pegar token'
$paste.SetBounds(22, 95, 120, 34)
$submit = [Windows.Forms.Button]::new()
$submit.Text = 'Confirmar y enviar'
$submit.SetBounds(152, 95, 145, 34)
$status = [Windows.Forms.Label]::new()
$status.SetBounds(22, 145, 436, 50)
$status.Text = 'El token se enviará por SSH al entorno privado del candidato.'

$paste.Add_Click({
    try {
        if ([Windows.Forms.Clipboard]::ContainsText()) {
            $field.Text = [Windows.Forms.Clipboard]::GetText()
        } else {
            $status.Text = 'El portapapeles no contiene texto.'
        }
    } catch {
        $status.Text = 'No se pudo acceder al portapapeles.'
    }
})
$submit.Add_Click({
    $token = $field.Text.Trim()
    if ($token -notmatch $tokenPattern) {
        $status.Text = 'Formato inválido. Copia el Source Token de la fuente HTTP.'
        return
    }
    $field.Clear()
    $field.Enabled = $false
    $paste.Enabled = $false
    $submit.Enabled = $false
    $status.Text = 'Guardando en Alwaysdata…'
    $form.Refresh()
    try {
        $reply = Send-PrivateToken $token
    } catch {
        $reply = 'SSH'
    } finally {
        $token = $null
    }
    if ($reply -ceq 'GUARDADO') {
        $status.Text = 'Guardado y verificado. El release activo sigue en producción.'
        return
    }
    $status.Text = switch ($reply) {
        'CANDIDATO' { 'El candidato no está preparado o cambió el release activo.' }
        'FORMATO' { 'Alwaysdata rechazó el formato del token.' }
        'ENTORNO' { 'El entorno privado no coincidió con lo esperado.' }
        default { 'SSH no confirmó el guardado.' }
    }
    $field.Enabled = $true
    $paste.Enabled = $true
    $submit.Enabled = $true
})
$form.AcceptButton = $submit
$form.Controls.AddRange(@($label, $field, $paste, $submit, $status))
$form.Add_FormClosed({ $field.Clear() })

if ($SelfTest) {
    if (!$field.UseSystemPasswordChar -or $field.ShortcutsEnabled -or
        'fixture-source-token_01' -notmatch $tokenPattern -or ('fixture' + [char]10 + 'code') -match $tokenPattern -or
        $Endpoint -notmatch $hostPattern -or 'https://s1.us.betterstackdata.com.example.org' -match $hostPattern) {
        throw 'Falló la comprobación del formulario.'
    }
    $field.Text = 'invalid token'
    $submit.PerformClick()
    $form.Dispose()
    'Formulario y validación local comprobados con datos ficticios. SSH no se contactó.'
    exit 0
}

[void]$form.ShowDialog()
