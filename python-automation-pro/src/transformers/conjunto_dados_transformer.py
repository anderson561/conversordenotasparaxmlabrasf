"""Saída "Conjunto de Dados" do Domínio (Importador) para NFS-e.

No Domínio (Utilitários > Importação > Importador > Conjunto de dados) o
"conjunto" é uma CONFIGURAÇÃO do importador: ele lê um arquivo XML de notas
num leiaute pré-definido. Este transformer gera o XML que o leiaute 129
"ConsultarNfseResposta" / "CompNfse - Nfse" (conjunto "NFST-e Salvador -
Tomador ... v3") lê: o XML da NFS-e da Prefeitura de Salvador (ABRASF 1.0 -
`Servico` direto sob `InfNfse`, sem `DeclaracaoPrestacaoServico`).

Regras de formato (leiaute 129 + arquivo real que o conjunto já importa):
- encoding ISO-8859-1 (caractere fora do Latin-1 sai como referência
  numérica `&#NNNN;`, nunca quebra a gravação);
- separador decimal VÍRGULA (`separador_decimal=","` do leiaute), 2 casas;
- `Aliquota` em FRAÇÃO (0,02 = 2%) - o conjunto multiplica por 100;
- datas com offset `-03:00` (o leiaute recorta os 10 primeiros caracteres);
- CNPJ/CPF COM máscara, como no arquivo real de Salvador;
- nomes de tag com a caixa EXATA do leiaute (o conjunto é sensível a
  maiúsculas/minúsculas): no tomador `CpfCnpj/CNPJ|CPF` e `CEP`; no
  prestador e intermediário `Cnpj`/`Cpf` e `Cep`.

Os valores vêm do MESMO objeto `Nfse` e com as MESMAS regras/sentinelas da
saída ABRASF 2.01 (`Abrasf201Transformer`); nada é inventado - campo sem
equivalente no modelo interno é omitido (ou sai vazio, como no arquivo real).
"""
import xml.etree.ElementTree as ET

from ..models.nfse_models import Nfse, Entidade
from .abrasf_transformer import Abrasf201Transformer

NS_NFSE_SALVADOR = 'http://www.abrasf.org.br/ABRASF/arquivos/nfse.xsd'
NS_XSD = 'http://www.w3.org/2001/XMLSchema'
NS_XSI = 'http://www.w3.org/2001/XMLSchema-instance'

ENCODING_CONJUNTO = 'ISO-8859-1'
SUFIXO_CONJUNTO = '_conjunto'
OFFSET_BRASILIA = '-03:00'


def nome_xml_conjunto(nome_xml: str) -> str:
    """`<nome>.xml` -> `<nome>_conjunto.xml` (mesma política de nomes da
    saída ABRASF, com sufixo que distingue o formato)."""
    base, sep, ext = nome_xml.rpartition('.')
    if not sep:
        return nome_xml + SUFIXO_CONJUNTO
    return f"{base}{SUFIXO_CONJUNTO}.{ext}"


class ConjuntoDadosTransformer:
    """Gera o XML de UMA NFS-e no leiaute 129 do Importador do Domínio."""

    # Lido pelo pipeline (`src/main.py`) para gravar o arquivo.
    output_encoding = ENCODING_CONJUNTO

    _digits = staticmethod(Abrasf201Transformer._digits)

    # ------------------------------------------------------------------
    # Formatação
    # ------------------------------------------------------------------
    @staticmethod
    def _dec(valor: float) -> str:
        return f"{valor:.2f}".replace('.', ',')

    @staticmethod
    def _pcc_combinada_em_csll(v) -> bool:
        """Retenção PIS+COFINS+CSLL COMBINADA ("Contribuições Sociais -
        Retidas" do DANFSe, sem abertura individual) vai inteira para
        `ValorCsll` quando a nota não traz PIS/COFINS/CSLL separados - o
        conjunto 111 do Domínio nunca lê `OutrasRetencoes` e ativa o CRF por
        `ValorCsll > 0` (convenção de Salvador, já validada na importação).
        Achado real 2026-12-04: NFS-e nº 6041 (Rio de Janeiro/RJ). Só no
        Conjunto de Dados; a saída ABRASF continua somando em OutrasRetencoes.

        Decisão do usuário (2026-12-16): a combinada é o ÚNICO valor de PCC
        da nota - PIS/COFINS/CSLL impressos ao lado dela são desconsiderados
        (ValorPis/ValorCofins 0,00, ValorCsll = só a combinada, sem somar).
        Antes a regra exigia PIS/COFINS/CSLL zerados e, com PIS/COFINS
        preenchidos, a combinada ia para OutrasRetencoes (que o Domínio não
        lê) e PIS/COFINS saíam em paralelo."""
        return v.valor_contribuicoes_sociais_retidas > 0

    @staticmethod
    def _aliquota(aliquota: float) -> str:
        return Abrasf201Transformer._format_aliquota(aliquota).replace('.', ',')

    @staticmethod
    def _data_hora(dt) -> str:
        return dt.strftime('%Y-%m-%dT%H:%M:%S') + OFFSET_BRASILIA

    @staticmethod
    def _competencia(nfse: Nfse) -> str:
        comp = getattr(nfse, "competencia", None) or nfse.data_emissao
        return comp.strftime('%Y-%m-%d') + 'T00:00:00' + OFFSET_BRASILIA

    @staticmethod
    def _item_lista(servico_codigo: str) -> str:
        """Item da LC 116 como no XML de Salvador: só dígitos, sem zeros à
        esquerda (4.12 -> "412", 01.05 -> "105")."""
        digitos = ''.join(ch for ch in (servico_codigo or '') if ch.isdigit())
        return digitos.lstrip('0') or digitos

    @classmethod
    def _documento(cls, raw_doc: str, preferred: str = "cnpj"):
        """`("cnpj"|"cpf", valor mascarado)` - mesma decisão de tipo e o mesmo
        fallback (zfill) de `Abrasf201Transformer._append_cpf_cnpj`."""
        doc = cls._digits(raw_doc)
        if len(doc) == 14:
            tipo = "cnpj"
        elif len(doc) == 11:
            tipo = "cpf"
        else:
            tipo = preferred
            doc = doc[:11].zfill(11) if tipo == "cpf" else doc[:14].zfill(14)
        if tipo == "cnpj":
            return tipo, f"{doc[:2]}.{doc[2:5]}.{doc[5:8]}/{doc[8:12]}-{doc[12:]}"
        return tipo, f"{doc[:3]}.{doc[3:6]}.{doc[6:9]}-{doc[9:]}"

    # ------------------------------------------------------------------
    # Montagem
    # ------------------------------------------------------------------
    def transform(self, nfse: Nfse) -> str:
        root = ET.Element('ConsultarNfseResposta')
        root.set('xmlns:xsd', NS_XSD)
        root.set('xmlns:xsi', NS_XSI)
        root.set('xmlns', NS_NFSE_SALVADOR)
        lista = ET.SubElement(root, 'ListaNfse')
        lista.append(self._build_comp_nfse(nfse))
        ET.indent(root, space='  ')
        # Bytes em ISO-8859-1 (fora do Latin-1 vira `&#NNNN;`) decodificados
        # de volta: o texto devolvido só tem caracteres Latin-1 e o pipeline
        # o grava com `output_encoding`, byte a byte o que o ET serializou.
        return ET.tostring(root, encoding=ENCODING_CONJUNTO, xml_declaration=True,
                           short_empty_elements=False).decode(ENCODING_CONJUNTO)

    def _build_comp_nfse(self, nfse: Nfse) -> ET.Element:
        v = nfse.valores
        pcc_em_csll = self._pcc_combinada_em_csll(v)
        comp = ET.Element('CompNfse')
        nfse_xml = ET.SubElement(comp, 'Nfse')
        inf = ET.SubElement(nfse_xml, 'InfNfse')

        ET.SubElement(inf, 'Numero').text = nfse.numero
        ET.SubElement(inf, 'CodigoVerificacao').text = (
            getattr(nfse, 'codigo_verificacao', None) or "000000000")
        ET.SubElement(inf, 'DataEmissao').text = self._data_hora(nfse.data_emissao)
        ET.SubElement(inf, 'NaturezaOperacao').text = "1"
        if nfse.regime_especial_tributacao:
            ET.SubElement(inf, 'RegimeEspecialTributacao').text = nfse.regime_especial_tributacao
        elif nfse.optante_simples_nacional:
            ET.SubElement(inf, 'RegimeEspecialTributacao').text = "6"
        ET.SubElement(inf, 'OptanteSimplesNacional').text = "1" if nfse.optante_simples_nacional else "2"
        ET.SubElement(inf, 'IncentivadorCultural').text = "1" if nfse.incentivador_cultural else "2"
        ET.SubElement(inf, 'Competencia').text = self._competencia(nfse)
        ET.SubElement(inf, 'OutrasInformacoes').text = "Convertido de PDF - Conjunto de Dados"

        servico = ET.SubElement(inf, 'Servico')
        valores = ET.SubElement(servico, 'Valores')
        ET.SubElement(valores, 'ValorServicos').text = self._dec(v.valor_servicos)
        ET.SubElement(valores, 'ValorDeducoes').text = self._dec(v.valor_deducoes)
        pis, cofins, csll = Abrasf201Transformer._pis_cofins_csll(nfse)
        ET.SubElement(valores, 'ValorPis').text = self._dec(pis)
        ET.SubElement(valores, 'ValorCofins').text = self._dec(cofins)
        ET.SubElement(valores, 'ValorInss').text = self._dec(v.valor_inss)
        ET.SubElement(valores, 'ValorIr').text = self._dec(v.valor_ir)
        ET.SubElement(valores, 'ValorCsll').text = self._dec(
            v.valor_contribuicoes_sociais_retidas if pcc_em_csll else csll)
        ET.SubElement(valores, 'IssRetido').text = "1" if v.iss_retido else "2"
        ET.SubElement(valores, 'ValorIss').text = self._dec(v.valor_iss)
        # Decisão do usuário (2026-11-27): só quando o ISS retido foi de fato
        # lido (`valor_iss_retido` > 0, o mesmo campo do ABRASF); faltando ou
        # zero, a tag é omitida - sem fallback para ValorIss e sem "0,00".
        if v.valor_iss_retido > 0:
            ET.SubElement(valores, 'ValorIssRetido').text = self._dec(v.valor_iss_retido)
        ET.SubElement(valores, 'OutrasRetencoes').text = self._dec(
            v.outras_retencoes if pcc_em_csll
            else Abrasf201Transformer._outras_retencoes_total(nfse))
        ET.SubElement(valores, 'BaseCalculo').text = self._dec(v.base_calculo)
        ET.SubElement(valores, 'Aliquota').text = self._aliquota(v.aliquota)
        ET.SubElement(valores, 'ValorLiquidoNfse').text = self._dec(v.valor_liquido_nfse)
        # Mesmo valor que a saída ABRASF emite nesses dois campos.
        ET.SubElement(valores, 'DescontoIncondicionado').text = self._dec(0.0)
        ET.SubElement(valores, 'DescontoCondicionado').text = self._dec(0.0)

        item = self._item_lista(nfse.servico_codigo)
        ET.SubElement(servico, 'ItemListaServico').text = item
        ET.SubElement(servico, 'CodigoCnae').text = getattr(nfse, 'codigo_cnae', None) or "0000000"
        ET.SubElement(servico, 'CodigoTributacaoMunicipio').text = item
        ET.SubElement(servico, 'Discriminacao').text = nfse.discriminacao
        cod_mun_prestador = nfse.prestador.endereco.codigo_municipio
        ET.SubElement(servico, 'CodigoMunicipio').text = (
            nfse.municipio_incidencia_override or cod_mun_prestador)

        self._build_prestador(inf, nfse.prestador)
        self._build_tomador(inf, nfse.tomador)
        if getattr(nfse, 'intermediario', None):
            self._build_intermediario(inf, nfse.intermediario)

        orgao = ET.SubElement(inf, 'OrgaoGerador')
        ET.SubElement(orgao, 'CodigoMunicipio').text = cod_mun_prestador
        ET.SubElement(orgao, 'Uf').text = nfse.prestador.endereco.uf or "SP"

        # Grafia `ContrucaoCivil` (sem "s") é a do leiaute 129 e do XML real.
        obra = ET.SubElement(inf, 'ContrucaoCivil')
        ET.SubElement(obra, 'CodigoObra')
        ET.SubElement(obra, 'Art')
        return comp

    def _endereco(self, parent, ent: Entidade):
        end = ent.endereco
        el = ET.SubElement(parent, 'Endereco')
        ET.SubElement(el, 'Endereco').text = end.logradouro or "Não informado"
        ET.SubElement(el, 'Numero').text = end.numero or "S/N"
        if end.complemento:
            ET.SubElement(el, 'Complemento').text = end.complemento
        ET.SubElement(el, 'Bairro').text = end.bairro or "Não informado"
        return el

    def _contato(self, parent, ent: Entidade):
        if not (ent.email or ent.telefone):
            return
        contato = ET.SubElement(parent, 'Contato')
        if ent.telefone:
            ET.SubElement(contato, 'Telefone').text = self._digits(ent.telefone)[:11]
        if ent.email:
            ET.SubElement(contato, 'Email').text = ent.email[:80]

    def _build_prestador(self, inf, prest: Entidade):
        el = ET.SubElement(inf, 'PrestadorServico')
        ident = ET.SubElement(el, 'IdentificacaoPrestador')
        tipo, doc = self._documento(prest.cnpj_cpf, preferred="cnpj")
        ET.SubElement(ident, 'Cnpj' if tipo == "cnpj" else 'Cpf').text = doc
        if prest.inscricao_municipal:
            ET.SubElement(ident, 'InscricaoMunicipal').text = prest.inscricao_municipal
        ET.SubElement(el, 'RazaoSocial').text = (
            prest.razao_social.strip() or "Prestador Não Identificado na Extração")
        end = self._endereco(el, prest)
        ET.SubElement(end, 'CodigoMunicipio').text = prest.endereco.codigo_municipio
        ET.SubElement(end, 'Uf').text = prest.endereco.uf or "SP"
        ET.SubElement(end, 'Cep').text = self._digits(prest.endereco.cep) or "00000000"
        self._contato(el, prest)

    def _build_tomador(self, inf, tom: Entidade):
        el = ET.SubElement(inf, 'TomadorServico')
        ident = ET.SubElement(el, 'IdentificacaoTomador')
        cpf_cnpj = ET.SubElement(ident, 'CpfCnpj')
        tipo, doc = self._documento(tom.cnpj_cpf, preferred="cnpj")
        # Leiaute 129, registro 69: CNPJ/CPF do TOMADOR em MAIÚSCULAS.
        ET.SubElement(cpf_cnpj, 'CNPJ' if tipo == "cnpj" else 'CPF').text = doc
        if tom.inscricao_municipal:
            ET.SubElement(ident, 'InscricaoMunicipal').text = tom.inscricao_municipal
        ET.SubElement(el, 'RazaoSocial').text = (
            tom.razao_social.strip() or "Tomador Não Identificado na Extração")
        end = self._endereco(el, tom)
        ET.SubElement(end, 'CodigoMunicipio').text = tom.endereco.codigo_municipio or "3550308"
        ET.SubElement(end, 'Uf').text = tom.endereco.uf or "SP"
        # Leiaute 129, registro 70: CEP do TOMADOR em MAIÚSCULAS.
        ET.SubElement(end, 'CEP').text = self._digits(tom.endereco.cep) or "00000000"
        self._contato(el, tom)

    def _build_intermediario(self, inf, inter: Entidade):
        el = ET.SubElement(inf, 'IntermediarioServico')
        ET.SubElement(el, 'RazaoSocial').text = (
            inter.razao_social.strip() or "Intermediário Não Identificado")
        cpf_cnpj = ET.SubElement(el, 'CpfCnpj')
        tipo, doc = self._documento(inter.cnpj_cpf, preferred="cnpj")
        ET.SubElement(cpf_cnpj, 'Cnpj' if tipo == "cnpj" else 'Cpf').text = doc
        if inter.inscricao_municipal:
            ET.SubElement(el, 'InscricaoMunicipal').text = inter.inscricao_municipal
