[CmdletBinding()]
param([string]$Editor = "")
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path "$PSScriptRoot/../..").Path
$Project = Join-Path $Root 'Game'
$Version = (Get-Content "$Project/ProjectSettings/ProjectVersion.txt" -First 1).Split(' ')[1]
if (!$Editor) { $Editor = "$env:ProgramFiles/Unity/Hub/Editor/$Version/Editor/Unity.exe" }
if (!(Test-Path -LiteralPath $Editor)) { throw "Install Unity $Version via Hub or specify -Editor" }
$null = New-Item -ItemType Directory -Force -Path "$Root/Builds"
$Log = "$Root/Builds/Windows-build.log"
$ArgsList = @('-batchmode','-quit','-projectPath',('"{0}"' -f $Project),'-buildTarget','Win64','-executeMethod','Panos.Editor.WindowsProject.Build','-logFile',('"{0}"' -f $Log))
$Process = Start-Process -FilePath $Editor -Wait -PassThru -ArgumentList $ArgsList
if ($Process.ExitCode -ne 0 -or !(Test-Path "$Root/Builds/Windows/pAnosEvolution.exe")) {
    if (Test-Path $Log) { Get-Content $Log -Tail 40 }
    throw "Unity build failed. See $Log"
}
Write-Output "Ready: $Root/Builds/Windows/pAnosEvolution.exe"
