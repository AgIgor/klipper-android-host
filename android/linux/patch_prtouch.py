# Corrige o PRTOUCH_PROBE_ZOFFSET do fork jpcurti (klippy/extras/prtouch.py).
# Roda a cada início (start.sh). Não faz nada se o arquivo não existe ou já foi corrigido.
#
# Dois problemas no original:
#  1. No Klipper novo, probe.run_single_probe devolve um probe_result (namedtuple);
#     "z_probe[2] = ..." dá TypeError e o comando termina em "Internal error".
#  2. Com CR-Touch/BLTouch a conta estava errada: z_adjust = diferença + z_offset inteiro
#     (ex.: 0,058 + 2,173 = 2,231) e o APPLY_Z_ADJUST subia o bico 2 mm.
#
# Conta certa: no mesmo ponto, o CR-Touch mede a mesa em P e o bico encosta em N.
# Diferença d = N - P (o fork já calcula: "Calculated z_offset").
# Se d > 0, o bico encosta mais alto do que o CR-Touch acha: o z_offset do CR-Touch
# diminui d (novo = atual - d), e na hora equivale a SET_GCODE_OFFSET Z=d.
import os
import sys

MARCA = "# kh-patch prtouch v1"
INICIO = "        z_adjust = z_offset + start_z_offset\n"
FIM = "        self.probe_calibrate_finalize(z_probe)\n"
NOVO = """        """ + MARCA + """: conta certa para CR-Touch e sem alterar o probe_result
        novo = start_z_offset - z_offset
        gcode = self.obj.printer.lookup_object('gcode')
        if gcmd.get_int('APPLY_Z_ADJUST', 0) == 1:
            # absoluto (Z=), não Z_ADJUST: rodar de novo não acumula
            gcode.run_script_from_command('SET_GCODE_OFFSET Z=%f MOVE=1' % (z_offset,))
        configfile = self.obj.printer.lookup_object('configfile')
        configfile.set(self.cfg.probe_name, 'z_offset', "%.3f" % (novo,))
        gcode.respond_info(
            "%s: bico x sensor = %.3f mm. z_offset %.3f -> %.3f\\n"
            "SAVE_CONFIG grava o novo valor (e reinicia)."
            % (self.cfg.probe_name, z_offset, start_z_offset, novo))
"""


def main(caminho):
    try:
        s = open(caminho, encoding="utf-8").read()
    except OSError:
        return 0
    if MARCA in s:
        return 0
    i = s.find(INICIO)
    j = s.find(FIM, i if i >= 0 else 0)
    if i < 0 or j < 0:
        print("patch_prtouch: trecho não encontrado, prtouch.py não alterado")
        return 0
    s = s[:i] + NOVO + s[j + len(FIM):]
    open(caminho, "w", encoding="utf-8").write(s)
    print("patch_prtouch: PRTOUCH_PROBE_ZOFFSET corrigido")
    return 0


# hx711s.py: a resposta do sensor chega na thread da serial, e o fork espera ali com
# reactor.pause (só vale na thread principal). Quando as duas coincidem dá
# "greenlet.error: Cannot switch to a different thread", a leitura se perde, o bico
# desce até o fim do curso ("Tri by Dirzctl run over") e a posição de Z fica errada.
HX_MARCA = "# kh-patch hx711s v1"
HX_VELHO = "        while self.need_wait:\n            self.delay_s(0.001)\n"
HX_NOVO = ("        while self.need_wait:  " + HX_MARCA + ": thread da serial, sem reactor\n"
           "            time.sleep(0.001)\n")


def hx711s(caminho):
    try:
        s = open(caminho, encoding="utf-8").read()
    except OSError:
        return
    if HX_MARCA in s:
        return
    if s.count(HX_VELHO) != 1 or "import time" not in s:
        print("patch_prtouch: trecho do hx711s.py não encontrado, não alterado")
        return
    open(caminho, "w", encoding="utf-8").write(s.replace(HX_VELHO, HX_NOVO))
    print("patch_prtouch: hx711s.py corrigido (thread da serial)")


if __name__ == "__main__":
    alvo = sys.argv[1] if len(sys.argv) > 1 else "/root/klipper/klippy/extras/prtouch.py"
    hx711s(os.path.join(os.path.dirname(alvo), "hx711s.py"))
    sys.exit(main(alvo))
