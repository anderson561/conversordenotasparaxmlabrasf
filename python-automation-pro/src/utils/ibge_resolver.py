"""
Módulo de resolução e validação de códigos IBGE municipais.

Utiliza uma lógica de "Cascata de Validação":
  1. Tenta extrair o código IBGE diretamente do texto do PDF
  2. Valida se o código encontrado é compatível com a UF detectada
  3. Aplica fallback dinâmico por UF caso nenhum código válido seja encontrado
"""

import re
import unicodedata


def _normaliza_nome(nome: str) -> str:
    """Nome de município sem acento/pontuação, em caixa alta e com espaços
    colapsados — chave estável para comparar o que a nota imprime."""
    sem_acento = unicodedata.normalize('NFKD', nome or '').encode('ascii', 'ignore').decode('ascii')
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', '', sem_acento)).strip().upper()


class IBGEResolver:
    """
    Extrai e valida códigos IBGE de texto bruto de NFS-e.

    Previne erros de cross-check entre UF e código municipal
    (ex: código de Alagoas "27..." em nota da Bahia "BA").
    """

    # Mapeamento oficial dos prefixos IBGE por Estado
    UF_PREFIXES = {
        "AC": "12", "AL": "27", "AM": "13", "AP": "16", "BA": "29",
        "CE": "23", "DF": "53", "ES": "32", "GO": "52", "MA": "21",
        "MG": "31", "MS": "50", "MT": "51", "PA": "15", "PB": "25",
        "PE": "26", "PI": "22", "PR": "41", "RJ": "33", "RN": "24",
        "RO": "11", "RR": "14", "RS": "43", "SC": "42", "SE": "28",
        "SP": "35", "TO": "17"
    }
    # Códigos IBGE válidos (capitais) usados como fallback seguro por UF.
    DEFAULT_CODES_BY_UF = {
        "AC": "1200401", "AL": "2704302", "AM": "1302603", "AP": "1600303",
        "BA": "2927408", "CE": "2304400", "DF": "5300108", "ES": "3205309",
        "GO": "5208707", "MA": "2111300", "MG": "3106200", "MS": "5002704",
        "MT": "5103403", "PA": "1501402", "PB": "2507507", "PE": "2611606",
        "PI": "2211001", "PR": "4106902", "RJ": "3304557", "RN": "2408102",
        "RO": "1100205", "RR": "1400100", "RS": "4314902", "SC": "4205407",
        "SE": "2800308", "SP": "3550308", "TO": "1721000",
    }

    # Nome de cada capital em DEFAULT_CODES_BY_UF (normalizado): um município
    # lido que É a capital da UF resolve corretamente no fallback final e não
    # deve ser sinalizado como "não resolvido".
    CAPITAL_NAMES_BY_UF = {
        "AC": "RIO BRANCO", "AL": "MACEIO", "AM": "MANAUS", "AP": "MACAPA",
        "BA": "SALVADOR", "CE": "FORTALEZA", "DF": "BRASILIA", "ES": "VITORIA",
        "GO": "GOIANIA", "MA": "SAO LUIS", "MG": "BELO HORIZONTE",
        "MS": "CAMPO GRANDE", "MT": "CUIABA", "PA": "BELEM", "PB": "JOAO PESSOA",
        "PE": "RECIFE", "PI": "TERESINA", "PR": "CURITIBA", "RJ": "RIO DE JANEIRO",
        "RN": "NATAL", "RO": "PORTO VELHO", "RR": "BOA VISTA",
        "RS": "PORTO ALEGRE", "SC": "FLORIANOPOLIS", "SE": "ARACAJU",
        "SP": "SAO PAULO", "TO": "PALMAS",
    }

    KNOWN_CITIES = {
        "CAMACARI": "2905701", "CAMAÇARI": "2905701",
        # Achado real 2026-08-24 (nota nº 122/VITORIOS EMPILHADEIRAS, layout
        # Simões Filho/BA): o código anterior (2929206) estava ERRADO — a
        # própria Prefeitura Municipal de Simões Filho imprime na nota o
        # código oficial "2930709 - Simões Filho - BA" (campo "Local de
        # Recolhimento"), confirmado contra a fonte oficial do IBGE
        # (cidades.ibge.gov.br/brasil/ba/simoes-filho). Afeta também o
        # prestador fixo do LAYOUT_PJB_LOCACAO (mesma cidade).
        "SIMOES FILHO": "2930709", "SIMÕES FILHO": "2930709",
        "LAURO DE FREITAS": "2919207",
        "FEIRA DE SANTANA": "2910800",
        "BARREIRAS": "2903201",
        "OSASCO": "3534401",
        # Extrema/MG - locador da "FATURA DE LOCAÇÃO" com PERÍODO DE REFERÊNCIA
        # (LAYOUT_FATURA_LOCACAO_PERIODO, EXTREMA LOCACAO DE EQUIPAMENTOS LTDA,
        # 2026-10-28); sem a entrada caía no fallback de Belo Horizonte. Código
        # conferido na API oficial do IBGE (servicodados.ibge.gov.br/api/v1/
        # localidades/municipios/3125101 -> "Extrema", MG; único município
        # com esse nome no país). LAYOUT_NEOTAGUS_LOCACAO já usava o mesmo
        # código fixo.
        "EXTREMA": "3125101",
        "CUIABA": "5103403", "CUIABÁ": "5103403",
        "CAMPINA GRANDE": "2504009",
        "CAMPINAS": "3509502",
        "BRASILIA": "5300108", "BRASÍLIA": "5300108",
        "SALVADOR": "2927408",
        "SAO PAULO": "3550308", "SÃO PAULO": "3550308",
        "RIO DE JANEIRO": "3304557",
        "VARGEM GRANDE PAULISTA": "3556453",
        # Pojuca/BA - corrigido 2026-10-20: o valor anterior (2925303) é o de
        # PORTO SEGURO/BA. A nota nº 73 (DANFSe v2.0, tomador SINAL
        # CONSTDRUTORA, Pojuca) imprime "Código IBGE / CEP 2925204 /
        # 48120-000", e a API oficial do IBGE confirma 2925204 = Pojuca e
        # 2925303 = Porto Seguro (servicodados.ibge.gov.br/api/v1/
        # localidades/municipios/<código>). Afeta o mesmo tomador SINAL nos
        # layouts ARMAC e Iaçu, que imprimem só o NOME do município.
        "POJUCA": "2925204",
        # Lajedinho/BA (incidência do ISSQN da nota nº 73, obra CONDER) e
        # Serrinha/BA (prestador W M K CONSTRUCOES) - códigos impressos na
        # própria nota e conferidos na API oficial do IBGE (2026-10-20).
        "LAJEDINHO": "2919009",
        "SERRINHA": "2930501",
        "IACU": "2912707", "IAÇU": "2912707",
        "MATA DE SAO JOAO": "2921005", "MATA DE SÃO JOÃO": "2921005",
        "ROSARIO DA LIMEIRA": "3156452", "ROSÁRIO DA LIMEIRA": "3156452",
        "BROTAS DE MACAUBAS": "2904506", "BROTAS DE MACAÚBAS": "2904506",
        "GUARULHOS": "3518800",
        "MONTE SANTO": "2921550",
        "SAO JOSE": "4216602", "SÃO JOSÉ": "4216602",  # São José/SC (Grande Florianópolis)
        "SANTOS": "3548500",
        "VINHEDO": "3556701",
        # Jundiaí/SP - prestador da DANFSe v2.0 GissOnline (nota nº 42,
        # YANKATU DESIGN, 2026-10-20). A nota imprime só o CEP no campo
        # "CÓDIGO IBGE / CEP"; código conferido na API oficial do IBGE
        # (servicodados.ibge.gov.br/api/v1/localidades/municipios/3525904).
        "JUNDIAI": "3525904", "JUNDIAÍ": "3525904",
        "GOIANIA": "5208707", "GOIÂNIA": "5208707",
        "BARUERI": "3505708",
        # Rio Largo/AL - onde fica o Aeroporto Zumbi dos Palmares, sede da
        # filial "AGENCIA AEROPORTO MACEIO" da Localiza (achado real, nota
        # AAMCZ-529060). Sem esta entrada caía em Maceió (2704302), a capital
        # da UF. ATENÇÃO: o cross-check habitual pela faixa de CEP NÃO vale
        # aqui - a própria nota imprime "51700-000", que é faixa de Recife/PE
        # (Rio Largo/AL é 57100-xxx); conferido na imagem, o erro é do emitente,
        # não do OCR. Código confirmado na API oficial do IBGE
        # (servicodados.ibge.gov.br/api/v1/localidades/estados/AL/municipios).
        "RIO LARGO": "2707701",
        # Joinville/SC - município do prestador do LAYOUT_ROTAEXATA_LOCACAO.
        # Sem esta entrada a cidade caía no fallback silencioso de Salvador/BA,
        # que ali seria especialmente difícil de notar (o TOMADOR da nota é de
        # Salvador de verdade).
        "JOINVILLE": "4209102",
        # Ribeirão Preto/SP - prestador e município de incidência do
        # LAYOUT_RIBEIRAO_PRETO (nota nº 469). Sem esta entrada caía no
        # fallback silencioso de Salvador/BA (default_code), especialmente
        # difícil de notar aqui porque o TOMADOR da nota é de fato de
        # Feira de Santana/BA (já cadastrada acima) - as duas entidades
        # cairiam no MESMO código por motivos diferentes.
        "RIBEIRAO PRETO": "3543402", "RIBEIRÃO PRETO": "3543402",
        # Ribeirão Pires/SP - prestador e município de incidência do
        # LAYOUT_RIBEIRAO_PIRES (notas nº 20831/22716, AMBAR INOVACOES SPE LTDA,
        # 2026-11-19). Sem esta entrada caía no fallback da capital (São Paulo).
        "RIBEIRAO PIRES": "3543303", "RIBEIRÃO PIRES": "3543303",
        # Dias d'Ávila/BA - município do tomador da nota SETE CONNECT
        # (LAYOUT_NFCOM_SETE_CONNECT, nota nº 18770, achado real 2026-09-17).
        # Sem esta entrada caía no fallback silencioso de Salvador/BA.
        "DIAS DAVILA": "2910057", "DIAS DÁVILA": "2910057",
        # Grafia "DIAS D AVILA" (apóstrofo vira espaço) do letterhead da ELEVAR
        # (LAYOUT_NOTA_LOCACAO, nota nº 1245, achado real 2026-10-16); código
        # conferido na API do IBGE (municipios/2910057 -> "Dias d'Ávila", BA).
        "DIAS D AVILA": "2910057",
        # Mundo Novo/BA - prestador da DANFSe v2.0 nº 75 (RODRIGO GONCALVES DA
        # SILVA, "nfs 16.10.pdf" pág. 2, foto, achado real 2026-10-26): o
        # "Código IBGE / CEP" impresso (29.22102) sai ilegível no OCR. Código
        # conferido na API do IBGE (municipios/2922102 -> "Mundo Novo", BA);
        # homônimos de GO/MS barrados pelo prefixo de UF na validação.
        "MUNDO NOVO": "2922102",
        # João Pessoa/PB - prestador do LAYOUT_JOAO_PESSOA (nota nº 1001671,
        # ESPACO A COMERCIO DE MOVEIS LTDA, achado real 2026-09-23). Já era o
        # fallback de capital de "PB" em DEFAULT_CODES_BY_UF, mas sem esta
        # entrada em KNOWN_CITIES a busca por CITY_HINT falha e o endereço
        # cai na lógica de "sufixo conhecido" (usada para separar bairro de
        # município num endereço de UMA linha só, ex.: "TAMBAUZINHO JOAO
        # PESSOA" -> bairro "TAMBAUZINHO" + município "JOAO PESSOA") sem
        # nunca reconhecer "JOAO PESSOA" como cidade de verdade. Código
        # 2507507 confirmado em 2 fontes oficiais do IBGE (ibge.gov.br/
        # cidades-e-estados/pb/joao-pessoa.html e geoftp.ibge.gov.br,
        # "JOÃO PESSOA - PB 2507507").
        "JOAO PESSOA": "2507507", "JOÃO PESSOA": "2507507",
        # Santana de Parnaíba/SP - prestador do LAYOUT_NACIONAL_REFORMA (nota
        # nº 1/2, PATRICIA ONORI BORCHES SANCHEZ, MEI, achado real
        # 2026-09-30). Sem esta entrada, um documento em que o próprio código
        # IBGE impresso na nota não sobrevivesse ao OCR cairia no fallback
        # silencioso da capital do estado ("SP" -> São Paulo, 3550308) em vez
        # de Santana de Parnaíba (3547304) - confirmado na fonte oficial do
        # IBGE (cidades.ibge.gov.br/brasil/sp/santana-de-parnaiba).
        "SANTANA DE PARNAIBA": "3547304", "SANTANA DE PARNAÍBA": "3547304",
        # Birigui/SP (DANFE nº 946, MUNDIAL INDUSTRIA METALURGICA) - emitente,
        # achado real 2026-10-29. Sem esta entrada caía no fallback da capital
        # da UF. Código conferido na API oficial do IBGE (servicodados.ibge.
        # gov.br/api/v1/localidades/municipios/3506508 -> "Birigui", SP).
        # Extrema/MG (DANFE nº 44986, COMERCIAL CASA DA LAVOURA) já está
        # registrada acima (3125101); Bragança Paulista/SP (DANFE nº 478012)
        # está mais abaixo (3507605).
        "BIRIGUI": "3506508",
        # Candeias/BA - município do tomador da nota nº 6013 (CLINICA MEDICINA
        # HUMANA LTDA -> MASSA ALIMENTAÇÃO E SERVIÇOS S/A, layout Camaçari
        # escaneado, achado real 2026-10-08). Sem esta entrada caía no
        # fallback silencioso de Salvador/BA (2927408), que NÃO é Candeias.
        # Código 2906501 conferido na API oficial do IBGE
        # (servicodados.ibge.gov.br/api/v1/localidades/municipios/2906501 ->
        # "Candeias", UF BA).
        "CANDEIAS": "2906501",
        # Petrolina/PE - prestador do LAYOUT_LOCALIZA_PETROLINA (fatura nº
        # 53044, MC LOCADORA PETROLINA LTDA). Sem esta entrada caía no
        # fallback da capital da UF (Recife, 2611606), e o teste do layout
        # chegou a fixar esse valor errado. Código 2611101 conferido na API
        # oficial do IBGE (servicodados.ibge.gov.br/api/v1/localidades/
        # municipios/2611101 -> "Petrolina", UF PE).
        "PETROLINA": "2611101",
        # Saubara/BA - sede do LAYOUT_SAUBARA/LAYOUT_SAUBARA_2 (NFS-e da
        # Prefeitura Municipal de Saubara, plataforma Link3; achado real
        # 2026-09-14, notas 202600000000351 e 202600000000080). Sem esta
        # entrada caía no fallback silencioso de Salvador/BA (2927408). Código
        # 2929750 conferido na API oficial do IBGE (servicodados.ibge.gov.br/
        # api/v1/localidades/municipios/2929750 -> "Saubara", UF BA; também
        # em /estados/BA/municipios) e impresso na própria nota ("COD.
        # MUNICIPIO GERADOR 2929750BA").
        "SAUBARA": "2929750",
        # Bragança Paulista/SP - prestador do LAYOUT_FATURA_LOCACAO_EQUIPAMENTOS
        # (fatura de locação nº 15827, IVAN BARBOZA CORREA, achado real
        # 2026-10-28; também emitente do DANFE nº 478012, STONE BUILDING SA
        # INDUSTRIA E COMERCIO). Sem esta entrada caía no fallback da capital
        # da UF (São Paulo, 3550308). Código 3507605 conferido na API oficial do IBGE
        # (servicodados.ibge.gov.br/api/v1/localidades/municipios/3507605 ->
        # "Bragança Paulista", UF SP).
        "BRAGANCA PAULISTA": "3507605", "BRAGANÇA PAULISTA": "3507605",
        # Eldorado do Sul/RS - sede do LAYOUT_ELDORADO_DO_SUL (NFS-e do portal
        # nfseeldoradodosul.govbr.cloud; achado real 2026-11-19, nota
        # 202600002955797, DELL COMPUTADORES DO BRASIL LTDA). Sem esta entrada
        # caía no fallback da capital da UF (Porto Alegre, 4314902). Código
        # 4306767 conferido na API oficial do IBGE (servicodados.ibge.gov.br/
        # api/v1/localidades/municipios/4306767 -> "Eldorado do Sul", UF RS).
        "ELDORADO DO SUL": "4306767",
        # Campo Bom/RS - prestador da NFFS-e nº 54381847 (TICKET SOLUCOES
        # HDFGT S.A., "STAUMMAQ 1.pdf" pág. 10, achado real 2026-12-30). Sem
        # esta entrada caía no fallback da capital da UF (Porto Alegre,
        # 4314902). A própria nota confirma o código: a "Chave de Acesso NFS-e
        # Nacional" impressa começa com o cMun 4303905.
        "CAMPO BOM": "4303905",
    }

    def __init__(self, default_uf: str = "BA", default_code: str = "2927408"):
        """
        Args:
            default_uf:   UF padrão para fallback quando a UF não for detectada.
            default_code: Código IBGE padrão (Salvador/BA = 2927408).
        """
        self.default_uf = default_uf.upper()
        self.default_code = default_code
        # (nome normalizado, UF) -> código da capital devolvido por FALLBACK
        # para um município que a nota IMPRIME mas que não consta em
        # KNOWN_CITIES (nem teve código IBGE legível no texto). Alimentado por
        # `extract_and_validate`; consultado por `aviso_fallback_capital` (o
        # `parse()` do extrator transforma em `Nfse.avisos`) e zerado por
        # `limpar_fallbacks_capital` a cada nota. Não muda o código devolvido.
        self._fallbacks_capital = {}

    def limpar_fallbacks_capital(self) -> None:
        self._fallbacks_capital = {}

    def aviso_fallback_capital(self, municipio: str, uf: str, codigo: str, papel: str = '') -> str:
        """Texto do aviso quando `codigo` foi o fallback da capital da UF para
        o `municipio` lido (e só nesse caso); `''` caso contrário."""
        chave = (_normaliza_nome(municipio), (uf or '').upper())
        if chave[0] and self._fallbacks_capital.get(chave) == codigo:
            quem = f" do {papel}" if papel else ""
            return (
                f"Município \"{municipio}\"/{chave[1]}{quem} não consta na tabela de "
                f"códigos IBGE do conversor — o CodigoMunicipio {codigo} (capital "
                f"da UF) foi usado como fallback e NÃO é confiável; confira o "
                f"código IBGE correto do município antes de importar"
            )
        return ''

    def extract_and_validate(self, text: str, detected_uf: str = "BA", city_hint: str = None, raw_doc_text: str = None) -> str:
        """
        Tenta extrair o código IBGE do texto e valida contra a UF detectada.
        """
        uf = detected_uf.upper()
        prefix_esperado = self.UF_PREFIXES.get(uf, self.UF_PREFIXES.get(self.default_uf, "29"))

        # 0. Lookup direto pelo nome do município (city_hint), antes de qualquer
        #    busca por padrão no texto — evita que "SALVADOR" no endereço do
        #    tomador retorne o código de Salvador para o prestador de Camaçari.
        # Quando o chamador não passa `city_hint` mas o próprio `text` é só o
        # NOME do município (curto, uma linha, sem dígito — ex.:
        # `extract_and_validate("Camacari", "BA")`), esse nome vale como hint:
        # sem isso o lookup abaixo era pulado e uma cidade JÁ cadastrada caía
        # na capital da UF (achado: telecom/FF, tomador "Camacari" saía
        # 2927408 em vez de 2905701).
        nome_lido = city_hint or (
            text if text and len(text) <= 60 and '\n' not in text and not re.search(r'\d', text) else ''
        )
        if nome_lido:
            hint_upper = re.sub(r'[^\w\s]', '', nome_lido).strip().upper()
            if hint_upper in self.KNOWN_CITIES:
                return self.KNOWN_CITIES[hint_upper]

        # 1. Busca todos os números de 5 a 7 dígitos no bloco da entidade
        candidates = re.findall(r'\b\d{5,7}\b', text)
        for candidate in candidates:
            if candidate.startswith(prefix_esperado):
                if len(candidate) == 7:
                    return candidate
                elif len(candidate) in (5, 6):
                    return candidate.ljust(7, '0')

        # 2. Busca no texto completo do documento (códigos IBGE explícitos)
        if raw_doc_text:
            candidates_full = re.findall(r'\b\d{7}\b', raw_doc_text)
            for candidate in candidates_full:
                if candidate.startswith(prefix_esperado):
                    return candidate

        # 3. Fallback por nome de capital no bloco da entidade (NÃO no doc inteiro)
        nome_busca = (city_hint or "").upper() + text.upper()
        p_rio = rf'R\s*I\s*O\s*D\s*E\s*[\s\n]*J\s*A\s*N\s*E\s*I\s*R\s*O'
        p_sp = rf'S\s*[AÃ]\s*O\s*[\s\n]*P\s*A\s*U\s*L\s*O'
        p_ssa = rf'S\s*A\s*L\s*V\s*A\s*D\s*O\s*R'

        if uf == "RJ" and re.search(p_rio, nome_busca, re.I):
            return "3304557"
        if uf == "SP" and re.search(p_sp, nome_busca, re.I):
            return "3550308"
        if uf == "BA" and re.search(p_ssa, nome_busca, re.I):
            return "2927408"

        # 4. Fallback final por UF (capital do estado)
        codigo = self.DEFAULT_CODES_BY_UF.get(uf, self.default_code)
        # Município LIDO na nota que não é a própria capital: o código acima é
        # um valor plausível porém não confiável — registra para o `parse()`
        # avisar. Só considera um nome de verdade (o `city_hint`, ou o
        # `text` quando ele mesmo é só um nome curto de uma linha); município
        # nem lido (vazio) segue como antes, sem registro.
        nome = _normaliza_nome(nome_lido)
        # "Não informado"/"Não identificado" são o PLACEHOLDER que os extratores
        # gravam quando nada foi lido — não são um município impresso.
        eh_placeholder = bool(re.match(r'^NAO\s+(?:INFORMAD|IDENTIFICAD|CONSTA|DISPONIV|LOCALIZAD|ENCONTRAD)', nome))
        tem_letras = len(re.sub(r'[^A-Z]', '', nome)) >= 3
        if nome and tem_letras and not eh_placeholder and nome != self.CAPITAL_NAMES_BY_UF.get(uf):
            self._fallbacks_capital[(nome, uf)] = codigo
        return codigo
