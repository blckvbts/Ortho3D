import pytest

from pypdf import PdfReader

from relatorios.pdf_unificado import (
    gerar_pdf_unificado
)

from gerenciamento.gerenciador_modelo import (
    GerenciadorModelo
)

from geometria.geometry import gerar_ortese

from modelos.validacao_anatomica import (
    validar_ortese
)


@pytest.fixture(scope="module")
def relatorio_tecnico():

    m1, m2, dados = gerar_ortese()

    validacao = validar_ortese(
        m1,
        m2
    )

    gerenciador = GerenciadorModelo()

    gerenciador.definir_modelo(
        "tubular",
        m1,
        m2,
        {},
        dados,
        validacao
    )

    return gerenciador.obter_relatorio()


@pytest.fixture
def arquivo_pdf(
    relatorio_tecnico,
    tmp_path
):

    arquivo = tmp_path / "relatorio.pdf"

    gerar_pdf_unificado(
        arquivo=str(arquivo),
        relatorio=relatorio_tecnico,
        autor="Equipe Ortho3D",
        instituicao="IFMA"
    )

    return arquivo


@pytest.mark.integration
@pytest.mark.slow
def test_criar_pdf(arquivo_pdf):

    assert arquivo_pdf.exists()

    assert arquivo_pdf.stat().st_size > 0


@pytest.mark.integration
@pytest.mark.slow
def test_assinatura_pdf(arquivo_pdf):

    with open(
        arquivo_pdf,
        "rb"
    ) as arquivo:

        assinatura = arquivo.read(5)

    assert assinatura == b"%PDF-"


@pytest.mark.integration
@pytest.mark.slow
def test_leitura_pdf(arquivo_pdf):

    leitor = PdfReader(
        str(arquivo_pdf)
    )

    assert len(leitor.pages) > 0


@pytest.mark.integration
@pytest.mark.slow
def test_conteudo_pdf(arquivo_pdf):

    leitor = PdfReader(
        str(arquivo_pdf)
    )

    texto = "\n".join(
        pagina.extract_text() or ""
        for pagina in leitor.pages
    )

    assert "Ortho3D" in texto

    assert "IFMA" in texto