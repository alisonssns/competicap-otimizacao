# =====================================================================
#  EXEMPLO (solucao de referencia): varredura + 2-opt em cada rota
#  Mostra como ler a instancia e gravar a solucao no formato exigido.
#  Os grupos devem SUPERAR este custo com a sua propria heuristica.
# =====================================================================
ARQ_INSTANCIA = "cvrp_instancia_A.txt"
ARQ_SAIDA     = "solucao_A.txt"
GRUPO         = "Exemplo do professor"

import math, time

def ler_instancia(arquivo):
    inst = {"coord": {}, "demanda": {}, "d": []}; secao = None
    for linha in open(arquivo, encoding="utf-8"):
        linha = linha.split("#")[0].strip()
        if not linha: continue
        p = linha.split(); chave = p[0].upper()
        if chave in ("NOME", "DIMENSAO", "CAPACIDADE", "VEICULOS", "DEPOSITO"):
            inst[chave.lower()] = p[1] if chave == "NOME" else int(p[1]); secao = None
        elif chave in ("PONTOS", "MATRIZ"): secao = chave
        elif chave == "FIM": break
        elif secao == "PONTOS":
            i, x, y, q = map(int, p[:4]); inst["coord"][i] = (x, y); inst["demanda"][i] = q
        elif secao == "MATRIZ": inst["d"].append([int(v) for v in p])
    return inst

def custo_rota(r, d):
    return sum(d[r[k]][r[k + 1]] for k in range(len(r) - 1))

def dois_opt(r, d):
    melhorou = True
    while melhorou:
        melhorou = False
        for i in range(1, len(r) - 2):
            for j in range(i + 1, len(r) - 1):
                delta = d[r[i-1]][r[j]] + d[r[i]][r[j+1]] - d[r[i-1]][r[i]] - d[r[j]][r[j+1]]
                if delta < 0:
                    r[i:j+1] = reversed(r[i:j+1]); melhorou = True
    return r

def varredura(inst):
    dep, (x0, y0), Q, q, d = inst["deposito"], inst["coord"][inst["deposito"]], inst["capacidade"], inst["demanda"], inst["d"]
    K = inst["veiculos"]
    ang = lambda i: math.atan2(inst["coord"][i][1] - y0, inst["coord"][i][0] - x0) % (2 * math.pi)
    ordem = sorted((i for i in inst["coord"] if i != dep), key=ang)
    melhor = None
    for s in range(len(ordem)):                       # testa todos os pontos de partida
        grupos, g, c = [], [], 0
        for i in ordem[s:] + ordem[:s]:
            if c + q[i] > Q: grupos.append(g); g, c = [], 0
            g.append(i); c += q[i]
        grupos.append(g)
        if len(grupos) > K:                           # usaria mais veiculos que a frota
            continue
        rotas = [dois_opt([dep] + g + [dep], d) for g in grupos]
        total = sum(custo_rota(r, d) for r in rotas)
        if melhor is None or total < melhor[0]: melhor = (total, rotas)
    if melhor is None:                                # nenhuma varredura coube na frota:
        grupos = empacotar(inst)                      # agrupa pelas demandas (First Fit Decreasing)
        rotas = [dois_opt([dep] + sorted(g, key=ang) + [dep], d) for g in grupos]
        melhor = (sum(custo_rota(r, d) for r in rotas), rotas)
    return melhor

def empacotar(inst):
    """First Fit Decreasing: distribui os clientes nos veiculos pela demanda (garante <= frota nas instancias geradas)"""
    q, Q = inst["demanda"], inst["capacidade"]
    grupos, cargas = [], []
    for i in sorted((i for i in q if i != inst["deposito"]), key=lambda i: -q[i]):
        for k in range(len(grupos)):
            if cargas[k] + q[i] <= Q: grupos[k].append(i); cargas[k] += q[i]; break
        else:
            grupos.append([i]); cargas.append(q[i])
    return grupos

def gravar_solucao(arquivo, grupo, inst, rotas):
    total = sum(custo_rota(r, inst["d"]) for r in rotas)
    with open(arquivo, "w", encoding="utf-8") as f:
        f.write(f"GRUPO {grupo}\nINSTANCIA {inst['nome']}\nCUSTO {total}\n")
        for r in rotas:
            f.write("ROTA " + " ".join(map(str, r)) + "\n")
    return total

if __name__ == "__main__":
    t0 = time.time()
    inst = ler_instancia(ARQ_INSTANCIA)
    total, rotas = varredura(inst)
    gravar_solucao(ARQ_SAIDA, GRUPO, inst, rotas)
    print(f"{inst['nome']}: custo {total} com {len(rotas)} rotas em {time.time() - t0:.2f} s -> {ARQ_SAIDA}")
