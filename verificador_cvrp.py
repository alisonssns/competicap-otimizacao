# =====================================================================
#  VERIFICADOR DA COMPETICAO DE HEURISTICAS PARA O CVRP
#  Otimizacao 2026.2 - BCC - IFPR Campus Pinhais
#  Le uma instancia e uma solucao, confere todas as regras, recalcula
#  o custo pela matriz de distancias e desenha as rotas.
#
#  No Colab: envie os dois arquivos (icone de pasta, a esquerda) e
#  ajuste os nomes abaixo. Depois execute a celula.
# =====================================================================

arq = "cvrp-n121-Q130.txt"

ARQ_INSTANCIA = f"inputs/{arq}"
ARQ_SOLUCAO   = f"outputs/out_{arq}"
DESENHAR      = True
ROTULOS       = True        # escreve o numero de cada cliente no grafico

import matplotlib.pyplot as plt

def _linhas_uteis(arquivo):
    """devolve as linhas sem comentarios (# ...) e sem linhas vazias"""
    for linha in open(arquivo, encoding="utf-8"):
        linha = linha.split("#")[0].strip()
        if linha:
            yield linha

def ler_instancia(arquivo):
    inst = {"coord": {}, "demanda": {}, "d": []}
    secao = None
    for linha in _linhas_uteis(arquivo):
        p = linha.split()
        chave = p[0].upper()
        if chave in ("NOME", "DIMENSAO", "CAPACIDADE", "VEICULOS", "DEPOSITO"):
            inst[chave.lower()] = p[1] if chave == "NOME" else int(p[1])
            secao = None
        elif chave in ("PONTOS", "MATRIZ"):
            secao = chave
        elif chave == "FIM":
            break
        elif secao == "PONTOS":
            i, x, y, q = map(int, p[:4])
            inst["coord"][i] = (x, y)
            inst["demanda"][i] = q
        elif secao == "MATRIZ":
            inst["d"].append([int(v) for v in p])
    n = inst["dimensao"]
    assert "veiculos" in inst, "a instancia nao informa VEICULOS (tamanho da frota)"
    assert len(inst["coord"]) == n, "numero de pontos diferente de DIMENSAO"
    assert len(inst["d"]) == n and all(len(l) == n for l in inst["d"]), "matriz com dimensao errada"
    return inst

def ler_solucao(arquivo):
    sol = {"grupo": "?", "instancia": "?", "custo": None, "rotas": []}
    for linha in _linhas_uteis(arquivo):
        p = linha.split()
        chave = p[0].upper()
        if chave == "GRUPO":
            sol["grupo"] = " ".join(p[1:])
        elif chave == "INSTANCIA":
            sol["instancia"] = p[1]
        elif chave == "CUSTO":
            sol["custo"] = int(p[1])
        elif chave == "ROTA":
            sol["rotas"].append([int(v) for v in p[1:]])
        else:
            raise ValueError(f"linha nao reconhecida na solucao: {linha}")
    return sol

def custo_rota(rota, d):
    return sum(d[rota[k]][rota[k + 1]] for k in range(len(rota) - 1))

def verificar(inst, sol, desenhar=True, rotulos=True):
    d, q, Q, dep = inst["d"], inst["demanda"], inst["capacidade"], inst["deposito"]
    clientes = [i for i in inst["coord"] if i != dep]
    erros = []
    if sol["instancia"] not in ("?", inst["nome"]):
        erros.append(f"a solucao diz INSTANCIA {sol['instancia']}, mas o arquivo e {inst['nome']}")
    visitas = {}
    total, carga_total = 0, 0
    K = inst["veiculos"]
    print(f"Grupo: {sol['grupo']}   Instancia: {inst['nome']}   Capacidade: {Q}   Frota: {K}\n")
    print(f"{'rota':>4} {'clientes':>8} {'carga':>7} {'custo':>7}   sequencia")
    for k, r in enumerate(sol["rotas"], 1):
        if len(r) < 3 or r[0] != dep or r[-1] != dep:
            erros.append(f"rota {k} nao comeca e termina no deposito {dep}")
        for i in r[1:-1]:
            if i == dep:
                erros.append(f"rota {k} passa pelo deposito no meio")
            elif i not in q:
                erros.append(f"rota {k}: ponto {i} nao existe")
            else:
                visitas[i] = visitas.get(i, 0) + 1
        carga = sum(q.get(i, 0) for i in r if i != dep)
        if carga > Q:
            erros.append(f"rota {k}: carga {carga} excede a capacidade {Q}")
        c = custo_rota(r, d) if all(i in q for i in r) else 0
        total += c; carga_total += carga
        seq = "-".join(map(str, r))
        print(f"{k:>4} {len(r) - 2:>8} {carga:>7} {c:>7}   {seq if len(seq) < 70 else seq[:67] + '...'}")
    faltam = [i for i in clientes if i not in visitas]
    repetidos = [i for i, v in visitas.items() if v > 1]
    if faltam:
        erros.append(f"clientes nao visitados: {faltam}")
    if repetidos:
        erros.append(f"clientes visitados mais de uma vez: {repetidos}")
    if len(sol["rotas"]) > K:
        erros.append(f"{len(sol['rotas'])} rotas, mas a frota tem apenas {K} veiculos")
    print(f"\nRotas (veiculos): {len(sol['rotas'])} de no maximo {K}   demanda atendida: {carga_total}")
    print(f"Custo recalculado pela matriz: {total}")
    if sol["custo"] is None:
        erros.append("a solucao nao informa a linha CUSTO")
    elif sol["custo"] != total:
        erros.append(f"CUSTO informado ({sol['custo']}) diferente do recalculado ({total})")
    else:
        print(f"Custo informado: {sol['custo']}  -> confere")
    print()
    if erros:
        print("SOLUCAO INVALIDA:")
        for e in erros:
            print("  -", e)
    else:
        print(f"SOLUCAO VALIDA.  Custo oficial = {total}")
    if desenhar:
        _desenhar(inst, sol, total, not erros, rotulos)
    return (not erros), total, erros

def _desenhar(inst, sol, total, valida, rotulos):
    coord, dep, q = inst["coord"], inst["deposito"], inst["demanda"]
    fig, ax = plt.subplots(figsize=(8, 8))
    cores = plt.cm.tab20.colors
    for k, r in enumerate(sol["rotas"]):
        pts = [coord[i] for i in r if i in coord]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], "-", color=cores[k % 20], lw=1.8,
                label=f"rota {k + 1} (carga {sum(q.get(i, 0) for i in r if i != dep)})")
    xs = [coord[i][0] for i in coord if i != dep]; ys = [coord[i][1] for i in coord if i != dep]
    ax.scatter(xs, ys, s=28, color="white", edgecolor="black", zorder=3)
    if rotulos:
        for i, (x, y) in coord.items():
            if i != dep:
                ax.annotate(str(i), (x, y), xytext=(3, 3), textcoords="offset points", fontsize=7)
    ax.scatter(*coord[dep], s=160, marker="s", color="black", zorder=4)
    ax.set_aspect("equal"); ax.grid(alpha=0.3)
    ax.set_title(f"{sol['grupo']} | {inst['nome']} | custo {total} | "
                 f"{len(sol['rotas'])} rotas | {'VALIDA' if valida else 'INVALIDA'}")
    if len(sol["rotas"]) <= 20:
        ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=8)
    plt.tight_layout(); plt.show()

if __name__ == "__main__":
    instancia = ler_instancia(ARQ_INSTANCIA)
    solucao = ler_solucao(ARQ_SOLUCAO)
    verificar(instancia, solucao, DESENHAR, ROTULOS)
