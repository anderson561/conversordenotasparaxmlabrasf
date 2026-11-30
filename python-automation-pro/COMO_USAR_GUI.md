# Guia de Uso: Interface Gráfica (GUI) - Conversor NFS-e

Este documento explica como utilizar a interface visual do Conversor de Notas Fiscais e Contratos de Locação (padrão ABRASF 2.01).

## 1. Como Iniciar

Existem duas formas de abrir a interface:

### Via Script (Desenvolvimento)

Se você tem o Python instalado, basta dar um duplo clique no arquivo:

- `executar_gui.bat`

### Via Executável (Produção)

Após rodar o script de build, você encontrará o executável em:

- `dist/nfse_converter_gui.exe`

---

## 2. Tipos de Arquivo Suportados

No campo **"Tipo de Arquivo"**, selecione uma das quatro opções:

| Opção | Descrição |
|---|---|
| **NFS-e (Padrão ABRASF 2.01)** | Converte PDFs de notas fiscais de serviço para XML ABRASF |
| **NF-e (DANFE Estadual - Modelo 55)** | Converte PDFs de notas fiscais eletrônicas estaduais |
| **CT-e OS (DACTE OS - Modelo 67)** | Converte **só** os DACTE OS (CT-e OS, Modelo 67) do PDF para XML CT-e OS (`cteOSProc`, leiaute oficial 4.00 do Modelo 67) e ignora as demais páginas (NFS-e, NF-e) |
| **Contrato de Locação (ABRASF XML)** | Gera XML ABRASF a partir de dados digitados do contrato (sem PDF) |

---

## 3. Conversão de NFS-e / NF-e / CT-e OS (via PDF)

Siga estes passos para converter PDFs:

1. **Selecionar Entrada (Pasta ou Arquivos)**:
   - Para processar todos os PDFs de uma pasta, clique no ícone de pasta 📂 ao lado do campo "Pasta de Entrada".
   - Para selecionar arquivos PDF individualmente, clique no ícone de PDF 📄. Você pode selecionar múltiplos arquivos segurando a tecla `Ctrl` ou `Shift`.
   - O campo de texto mostrará o caminho da pasta ou a quantidade de arquivos selecionados.
2. **Selecionar Pasta de Saída**: Clique no ícone ao lado do campo "Pasta de Saída". Selecione onde os XMLs serão salvos.
3. **Iniciar Conversão**: Clique no botão **"Iniciar Conversão"**.
4. **Formato do XML das NFS-e** (só com "Tipo de Arquivo" = NFS-e): abre a janela **"Formato do XML das NFS-e"** com três botões:
   - **ABRASF** — o XML ABRASF 2.01 de sempre (`..._NF_<número>.xml`).
   - **CONJUNTO DE DADOS** — o XML lido pelo conjunto de dados do Importador do Domínio (Utilitários > Importação > Importador > Conjunto de dados; leiaute "ConsultarNfseResposta" da NFS-e de Salvador). Os arquivos saem com `_conjunto` no fim do nome (`..._NF_<número>_conjunto.xml`).
   - **Cancelar** — nada é convertido.

   A conversão só começa depois da escolha; o log mostra o formato escolhido. NF-e (DANFE) e DACTE OS que estejam no mesmo PDF continuam virando XML NF-e/CT-e, qualquer que seja a escolha. Nas opções NF-e, CT-e OS e Contrato de Locação a janela não aparece.

### Selecionar páginas de um PDF com várias notas

Quando você converte **um único PDF** que contém **mais de uma nota válida** (uma por página), aparece a janela **"Selecionar páginas para conversão"** com uma **caixa de seleção por página** (rotulada com o número da página e o número da nota). Assim você pode:

- **Marcar páginas alternadas** (ex.: página 1, 3 e 6) e clicar em **"Converter selecionadas"** — só essas páginas viram XML.
- **"Marcar/limpar todas"** — alterna a seleção de todas as caixas de uma vez.
- **"Converter todas as válidas"** — converte todas as notas reconhecidas (equivale a não filtrar).

> Só as páginas com nota reconhecida aparecem na lista; páginas de lixo/comprovante são ignoradas automaticamente. O PDF inteiro é lido para reconhecer as notas — a seleção decide quais viram XML.

**Vários PDFs de uma vez:** com dois ou mais PDFs anexados (ou uma pasta), o programa primeiro analisa cada arquivo (o log mostra "Pré-analisando (1/3): ..." — com PDF escaneado pode demorar). Se algum deles tiver mais de uma nota, aparece UMA janela **"Selecionar notas para conversão (vários PDFs)"** com as notas separadas por arquivo (o nome do arquivo em negrito e, abaixo, "Página X — Nota Y"). Arquivos com uma única nota já vêm marcados. Os mesmos botões ("Converter selecionadas", "Marcar/limpar todas", "Converter todas as válidas") mais **"Cancelar"**. Arquivo sem nenhuma nota marcada não é convertido (o log avisa). Os nomes dos XMLs são os mesmos da conversão em lote. Se nenhum PDF tiver mais de uma nota, a conversão segue direto, sem janela.

> **Nome dos XMLs:** sempre `<nome do PDF>_Pagina_<página>_NF_<número>.xml`, na Pasta de Saída escolhida — com um ou vários PDFs, com ou sem seleção, com ou sem senha (ex.: `MAPA CONSULTORIA - 12.pdf` → `MAPA CONSULTORIA - 12_Pagina_1_NF_12.xml`). Até 27/10/2026 o PDF único saía como `temp_Pagina_..._NF_....xml`.

### Opção "CT-e OS (DACTE OS - Modelo 67)"

Use quando o PDF (ou a pasta) mistura DACTE OS com outras notas e você quer **só os CT-e OS**:

- Cada DACTE OS vira um XML CT-e OS no leiaute oficial 4.00 do Modelo 67 (`cteOSProc`), com o mesmo nome que já recebia na opção NFS-e (ex.: `..._Pagina_4_NF_000017268.xml`).
- As páginas que não são DACTE OS (NFS-e, NF-e) **não** são convertidas; o log mostra uma linha por página ignorada ("Página 1 não é DACTE OS (Modelo 67) — ignorada nesta opção") e o total.
- A janela de seleção de páginas lista só os DACTE OS (com um único DACTE OS no PDF ela nem aparece).
- Se o PDF não tiver nenhum DACTE OS, nada é gerado e aparece a mensagem "Nenhum DACTE OS (Modelo 67) encontrado no PDF ...". Numa pasta/lote, esse PDF conta como "Ignorado" e os demais seguem.

> **Importação no Domínio:** use `Utilitários > Importação > Importação Padrão > CT-e e CT-eOS > Arquivo XML` (rotina 2108). **Não** use a importação de NF-e (ela responde "Sem dados para importar. Nenhuma linha foi processada") nem a "CT-e e CT-eOS Portal" (rotina 4210, que busca o documento pela chave no portal e não lê o arquivo). O XML sai sem a assinatura digital do emitente (não temos o certificado dele) e, quando a nota não imprime algum campo obrigatório (CRT, CST, bairro), o log mostra um aviso "conferir" para aquela nota.

> Na opção **NFS-e (Padrão ABRASF 2.01)** nada muda: as NFS-e viram ABRASF e um DACTE OS que esteja no mesmo PDF continua virando XML CT-e automaticamente.

### PDFs protegidos por senha

Se algum PDF da seleção exigir **senha para abrir**, ao clicar em "Iniciar Conversão" aparece, antes de qualquer conversão, a janela **"PDF protegido por senha"** com o nome do arquivo e um campo de senha (use o ícone do olho para ver o que digitou).

- **OK** (ou a tecla `Enter`) — confirma a senha. Se estiver errada, a janela continua aberta com "Senha incorreta. Tente novamente." (sem limite de tentativas).
- **Pular este arquivo** — só aparece quando há mais de um arquivo; esse PDF não é convertido e os demais seguem.
- **Cancelar** — aborta tudo: nada é convertido.

> As senhas ficam só na memória durante essa conversão: não são gravadas em disco nem no log. Durante a leitura é usada uma cópia temporária sem senha do PDF, apagada ao final. PDFs sem senha de abertura seguem o fluxo normal, sem nenhuma pergunta.

---

## 4. Geração de XML para Contratos de Locação

Quando selecionar **"Contrato de Locação (ABRASF XML)"**, o formulário de dados aparecerá automaticamente:

### Mapeamento de papéis no XML
| Contrato | XML ABRASF |
|---|---|
| **Locador** (quem aluga o bem) | → `<Tomador>` |
| **Locatário** (quem usa o bem) | → `<Prestador>` |

### Campos a preencher

**Locador** (laranja):
- Razão Social / Nome
- CNPJ ou CPF
- Inscrição Municipal (opcional)
- Endereço completo (logradouro, número, bairro, município IBGE, UF, CEP)

**Locatário** (verde):
- Razão Social / Nome
- CNPJ ou CPF
- Inscrição Municipal (opcional)
- Endereço completo

**Dados do Serviço**:
- **Valor Mensal (R$)**: valor do aluguel mensal
- **Alíquota ISS**: ex. `0.03` para 3%
- **Código Serviço LC116**: padrão `0601` (locação de bens móveis)
- **Discriminação**: descrição livre do bem alugado (ex: "Locação de veículo CRUZE LT 2013, placa OLG-4701")

**Data de Emissão**:
- Clique em **"Escolher Data"** para abrir o calendário e selecionar a data.

### Regras automáticas do XML gerado
- `<Numero>` = **ano da data de emissão** (ex: `2026`)
- `<Acumulador>` = **916** (fixo)
- `<CodigoVerificacao>` = `CONTRATO`
- Arquivo salvo como: `CONTRATO_LOCACAO_<ANO>.xml`

---

## 5. Monitoramento e Resultados

- **Barra de Progresso**: Uma barra azul mostrará o avanço do processamento.
- **Log em Tempo Real**: Na parte inferior, você verá cada etapa sendo processada, avisos de erro ou arquivos ignorados.
- **Finalização**: Ao concluir, uma mensagem de sucesso aparecerá no rodapé.

---

## 6. Requisitos do Sistema

- **PDFs**: notas fiscais legíveis. PDFs **escaneados/imagem (sem texto)** também são aceitos — o conversor aplica OCR automaticamente (requer o **Tesseract OCR** instalado, com o pacote de idioma português `por`). O executável de produção já inclui as dependências Python; o Tesseract precisa estar instalado no sistema para OCR de PDFs de imagem. O programa procura o `tesseract.exe` nesta ordem: variável de ambiente `TESSERACT_CMD` (caminho completo do executável, para instalação fora do local padrão), `C:\Program Files\Tesseract-OCR\tesseract.exe` e, por último, o PATH. A pasta de idiomas pode ser indicada pela variável `TESSDATA_PREFIX`, lida pelo próprio Tesseract.
- **Pasta de Saída**: O programa criará a pasta caso ela não exista.
- **Avisos**: quando um campo não é encontrado com confiança, a nota é gerada mesmo assim e o log exibe um aviso (ex.: "Dados do tomador não identificados") — revise esses casos antes de importar no ERP.

---
> [!IMPORTANT]
> **Para Desenvolvedores**: Se você for executar o script `gui_app.py` diretamente via terminal, certifique-se de instalar as dependências completas com:
> `pip install -r requirements.txt` (traz o `flet==0.21.2`; não instale `flet[desktop]` por cima, que troca o flet por uma versão incompatível)
>
> O executável na pasta `dist/` já contém todas as dependências necessárias.
