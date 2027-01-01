# Installs or updates Hypnos on Windows. It does not need administrator permissions.
#
#   irm https://raw.githubusercontent.com/XanderL2/hypnos/main/install.ps1 | iex

function Install-Hypnos {
    $ErrorActionPreference = "Stop"
    $ProgressPreference = "SilentlyContinue"  # with the progress bar, the download is very slow
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $url = "https://github.com/XanderL2/hypnos/releases/latest/download"
    $file = "hypnos-Windows-X64.tar.gz"
    $programs = Join-Path $env:LOCALAPPDATA "Programs"
    $app = Join-Path $programs "hypnos"
    $temp = Join-Path ([IO.Path]::GetTempPath()) "hypnos-$([Guid]::NewGuid())"

    if (-not [Environment]::Is64BitOperatingSystem) {
        throw "Hypnos needs a 64-bit Windows."
    }
    if (Get-Process hypnos -ErrorAction SilentlyContinue) {
        throw "Hypnos is open. Close it and try again."
    }

    New-Item -ItemType Directory $temp | Out-Null
    try {
        Write-Host "Downloading Hypnos..."
        $download = Join-Path $temp $file
        $checksums = Join-Path $temp "checksums.txt"
        Invoke-WebRequest "$url/$file" -OutFile $download -UseBasicParsing
        Invoke-WebRequest "$url/checksums.txt" -OutFile $checksums -UseBasicParsing

        # Each line is: <sha256>  <name of the file>
        $line = Get-Content $checksums | Where-Object { ($_ -split "\s+")[1] -eq $file }
        if (-not $line) {
            throw "checksums.txt does not have $file. Nothing was installed."
        }
        $expected = ($line -split "\s+")[0]
        if ((Get-FileHash $download -Algorithm SHA256).Hash -ne $expected) {
            throw "The download is damaged or someone changed it. Nothing was installed."
        }

        # The tar of Windows: other programs, like Git, add a different one
        & "$env:SystemRoot\System32\tar.exe" -xzf $download -C $temp
        $newApp = Join-Path $temp "hypnos"
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path (Join-Path $newApp "hypnos.exe"))) {
            throw "The download can't be opened. Nothing was installed."
        }

        Write-Host "Installing in $app..."
        New-Item -ItemType Directory $programs -Force | Out-Null
        if (Test-Path $app) {
            Remove-Item $app -Recurse -Force
        }
        Copy-Item $newApp $app -Recurse

        Add-ToPath $app
    }
    finally {
        Remove-Item $temp -Recurse -Force -ErrorAction SilentlyContinue
    }

    Write-Host "Done. Open a new terminal and run: hypnos"
}

function Add-ToPath($folder) {
    # From the registry, to keep the variables inside the Path, like %USERPROFILE%
    $path = (Get-Item "HKCU:\Environment").GetValue("Path", "", "DoNotExpandEnvironmentNames")
    $folders = @($path -split ";" | Where-Object { $_ })

    if ($folders -notcontains $folder) {
        $newPath = ($folders + $folder) -join ";"
        Set-ItemProperty "HKCU:\Environment" -Name Path -Value $newPath -Type ExpandString

        # Changing any variable this way tells Windows to read the new Path
        [Environment]::SetEnvironmentVariable("HYPNOS_INSTALL", "1", "User")
        [Environment]::SetEnvironmentVariable("HYPNOS_INSTALL", [NullString]::Value, "User")
    }
}

Install-Hypnos
