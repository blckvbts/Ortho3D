import numpy as np
import pytest

from anatomia.secoes import PerfilAnatomico
from anatomia.antebraco import perfil_radio
from anatomia.mao import GeometriaMao
from anatomia.trajetoria import TrajetoriaCotovelo
from anatomia.cotovelo import GeometriaCotovelo


@pytest.mark.unit
def test_perfil_anatomico():

    perfil = PerfilAnatomico([
        (0, 80, 60),
        (100, 60, 40),
        (200, 50, 35)
    ])

    assert perfil.comprimento == 200

    assert perfil.a(0) == pytest.approx(40)
    assert perfil.b(0) == pytest.approx(30)

    assert perfil.a(200) == pytest.approx(25)
    assert perfil.b(200) == pytest.approx(17.5)


@pytest.mark.unit
def test_comprimento_radio():

    perfil = perfil_radio(
        comprimento_antebraco=180,
        comprimento_palmar=50
    )

    assert perfil.comprimento == pytest.approx(230)


@pytest.mark.unit
def test_dimensoes_punho():

    perfil = perfil_radio(
        comprimento_antebraco=180,
        largura_punho=50,
        profundidade_punho=35
    )

    assert perfil.a(180) == pytest.approx(25)
    assert perfil.b(180) == pytest.approx(17.5)


@pytest.mark.unit
def test_dimensoes_palma():

    perfil = perfil_radio(
        largura_palma=75,
        profundidade_palma=28
    )

    comprimento = perfil.comprimento

    assert perfil.a(comprimento) == pytest.approx(37.5)
    assert perfil.b(comprimento) == pytest.approx(14)


@pytest.mark.unit
def test_superficie_mao():

    geometria = GeometriaMao()

    X, Y, Z, T = geometria.superficie(
        n_z=50,
        n_theta=60
    )

    assert X.shape == Y.shape
    assert X.shape == Z.shape
    assert X.shape == T.shape

    assert np.all(np.isfinite(X))
    assert np.all(np.isfinite(Y))
    assert np.all(np.isfinite(Z))


@pytest.mark.unit
def test_lateralidade_mao():

    direita = GeometriaMao(
        lateralidade="direito"
    )

    esquerda = GeometriaMao(
        lateralidade="esquerdo"
    )

    theta = np.linspace(
        0,
        2 * np.pi,
        50
    )

    z = np.full_like(theta, 210.0)

    Xd, Yd, Zd = direita.mapear(theta, z)
    Xe, Ye, Ze = esquerda.mapear(theta, z)

    assert np.allclose(Xd, -Xe)
    assert np.allclose(Yd, Ye)
    assert np.allclose(Zd, Ze)


@pytest.mark.unit
def test_comprimento_trajetoria():

    trajetoria = TrajetoriaCotovelo(
        comprimento_braco=100,
        comprimento_antebraco=180,
        comprimento_palmar=50,
        raio_curvatura=60,
        angulo_flexao=90
    )

    esperado = (
        100
        + 180
        + 50
        + 60 * np.pi / 2
    )

    assert trajetoria.comprimento == pytest.approx(
        esperado
    )


@pytest.mark.unit
def test_referencial_ortonormal():

    trajetoria = TrajetoriaCotovelo()

    s, C, T, N, B = trajetoria.amostrar(
        quantidade=100
    )

    assert np.allclose(
        np.linalg.norm(T, axis=1),
        1
    )

    assert np.allclose(
        np.linalg.norm(N, axis=1),
        1
    )

    assert np.allclose(
        np.linalg.norm(B, axis=1),
        1
    )

    assert np.allclose(
        np.sum(T * N, axis=1),
        0,
        atol=1e-8
    )

    assert np.allclose(
        np.sum(T * B, axis=1),
        0,
        atol=1e-8
    )

    assert np.allclose(
        np.sum(N * B, axis=1),
        0,
        atol=1e-8
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    "angulo",
    [0, 30, 60, 90, 120]
)
def test_angulos_cotovelo(angulo):

    geometria = GeometriaCotovelo(
        angulo_flexao=angulo
    )

    X, Y, Z, T, S = geometria.superficie(
        n_s=50,
        n_theta=60
    )

    assert np.all(np.isfinite(X))
    assert np.all(np.isfinite(Y))
    assert np.all(np.isfinite(Z))