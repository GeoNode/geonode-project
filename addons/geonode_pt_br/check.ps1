param(
    [Parameter(Mandatory = $true)]
    [string]$GeoNodeRoot,

    [Parameter(Mandatory = $true)]
    [string]$MapStoreClientRoot
)

$ErrorActionPreference = 'Stop'

$djangoPo = Join-Path $GeoNodeRoot 'geonode\locale\pt_BR\LC_MESSAGES\django.po'
$djangoJsPo = Join-Path $GeoNodeRoot 'geonode\locale\pt_BR\LC_MESSAGES\djangojs.po'
$gnJson = Join-Path $MapStoreClientRoot 'geonode_mapstore_client\static\mapstore\gn-translations\data.pt-BR.json'
$msJson = Join-Path $MapStoreClientRoot 'geonode_mapstore_client\static\mapstore\ms-translations\data.pt-BR.json'

foreach ($path in @($djangoPo, $djangoJsPo, $gnJson, $msJson)) {
    if (-not (Test-Path -LiteralPath $path)) { throw "Arquivo ausente: $path" }
}

# Teste sintático de JSON sem converter chaves em objeto PowerShell (o MapStore
# diferencia maiúsculas e minúsculas em IDs de mensagem).
node -e "JSON.parse(require('fs').readFileSync(process.argv[1], 'utf8'))" $gnJson
if ($LASTEXITCODE -ne 0) { throw "JSON inválido: $gnJson" }
node -e "JSON.parse(require('fs').readFileSync(process.argv[1], 'utf8'))" $msJson
if ($LASTEXITCODE -ne 0) { throw "JSON inválido: $msJson" }

Write-Output 'Arquivos pt-BR e JSON do MapStore localizados e parseados com sucesso.'
Write-Output 'Para auditar traduções e placeholders, consulte TRADUCAO-PT_BR.md na raiz do projeto.'
