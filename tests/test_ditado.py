import json
import math
import os
import struct
import sys
import tempfile
import unittest
import wave
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import ditado  # noqa: E402


def criar_wav(caminho, trechos, taxa=8000):
    """trechos: lista de (duracao_s, amplitude) — amplitude 0 = silêncio."""
    amostras = []
    for duracao, amplitude in trechos:
        n = int(duracao * taxa)
        for i in range(n):
            valor = amplitude * math.sin(2 * math.pi * 440 * i / taxa)
            amostras.append(int(valor * 32767))
    with wave.open(caminho, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(taxa)
        wav.writeframes(struct.pack(f"<{len(amostras)}h", *amostras))


class TestAnaliseWav(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.wav = os.path.join(self.tmp.name, "teste.wav")

    def tearDown(self):
        self.tmp.cleanup()

    def test_detecta_dois_trechos_separados_por_pausa(self):
        criar_wav(self.wav, [(0.5, 0.0), (1.0, 0.6), (1.0, 0.0), (0.8, 0.6), (0.3, 0.0)])
        analise = ditado.analisar_wav(self.wav)
        self.assertEqual(analise.canais, 1)
        self.assertEqual(analise.taxa_amostragem_hz, 8000)
        self.assertAlmostEqual(analise.duracao_segundos, 3.6, delta=0.05)
        self.assertEqual(len(analise.segmentos), 2)
        self.assertAlmostEqual(analise.segmentos[0].inicio, 0.5, delta=0.1)
        self.assertAlmostEqual(analise.segmentos[1].inicio, 2.5, delta=0.1)

    def test_silencio_total_sem_segmentos(self):
        criar_wav(self.wav, [(1.0, 0.0)])
        analise = ditado.analisar_wav(self.wav)
        self.assertEqual(analise.segmentos, [])

    def test_pausa_curta_nao_separa(self):
        criar_wav(self.wav, [(0.6, 0.6), (0.2, 0.0), (0.6, 0.6)])
        analise = ditado.analisar_wav(self.wav, pausa_minima=0.4)
        self.assertEqual(len(analise.segmentos), 1)

    def test_arquivo_inexistente(self):
        with self.assertRaises(FileNotFoundError):
            ditado.analisar_wav(os.path.join(self.tmp.name, "nao-existe.wav"))

    def test_arquivo_que_nao_e_wav(self):
        caminho = os.path.join(self.tmp.name, "texto.wav")
        with open(caminho, "w") as f:
            f.write("isto não é áudio")
        with self.assertRaises(ValueError):
            ditado.analisar_wav(caminho)


class TestTranscricao(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.wav = os.path.join(self.tmp.name, "fala.wav")
        criar_wav(self.wav, [(0.3, 0.0), (1.0, 0.6), (0.5, 0.0)])

    def tearDown(self):
        self.tmp.cleanup()

    def test_sem_backend_marca_trecho_honestamente(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            resultado = ditado.transcrever(self.wav)
        self.assertIsNone(resultado["backend"])
        self.assertEqual(len(resultado["segmentos"]), 1)
        self.assertIn("configure um backend", resultado["segmentos"][0]["texto"])
        self.assertIn("aviso", resultado)

    def test_com_backend_usa_texto_do_comando(self):
        # Backend de mentira controlado pelo teste: só ecoa um texto fixo.
        comando = f'{sys.executable} -c "print(\'ola mundo ponto\')"'
        resultado = ditado.transcrever(self.wav, backend_cmd=comando)
        self.assertEqual(resultado["texto"], "Ola mundo.")
        self.assertEqual(resultado["backend"], comando)

    def test_backend_inexistente_gera_erro_claro(self):
        with self.assertRaises(RuntimeError):
            ditado.transcrever(self.wav, backend_cmd="programa-que-nao-existe-xyz {arquivo}")

    def test_exportacoes_txt_srt_json(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            resultado = ditado.transcrever(self.wav)
        txt = ditado.exportar(resultado, "txt")
        self.assertIn("Backend: nenhum", txt)
        srt = ditado.exportar(resultado, "srt")
        self.assertIn("-->", srt)
        self.assertIn(",", srt.split("-->")[0])  # timestamp SRT usa vírgula
        dados = json.loads(ditado.exportar(resultado, "json"))
        self.assertEqual(dados["arquivo"], "fala.wav")
        with self.assertRaises(ValueError):
            ditado.exportar(resultado, "pdf")


class TestFormatarDitado(unittest.TestCase):
    def test_comandos_de_pontuacao(self):
        entrada = ("bom dia vírgula tudo bem ponto de interrogação nova linha "
                   "estou bem ponto")
        self.assertEqual(ditado.formatar_ditado(entrada),
                         "Bom dia, tudo bem?\nEstou bem.")

    def test_ponto_final_e_capitalizacao(self):
        self.assertEqual(
            ditado.formatar_ditado("hoje eu estudei python ponto final amanhã tem mais ponto"),
            "Hoje eu estudei python. Amanhã tem mais.")

    def test_timestamp(self):
        self.assertEqual(ditado.formatar_timestamp(3661.5), "01:01:01.500")
        self.assertEqual(ditado.formatar_timestamp(61.25, srt=True), "00:01:01,250")


if __name__ == "__main__":
    unittest.main()
