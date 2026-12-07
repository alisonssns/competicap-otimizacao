import math, time
import random
import copy

random.seed(42)

# =================== INICIO FUNÇÕES QUE NÃO FIZ (apenas auxiliares) ===================

def ler_instancia(arquivo):
    inst = {"coord": {}, "demanda": {}, "d": []}
    secao = None
    for linha in open(arquivo, encoding="utf-8"):
        linha = linha.split("#")[0].strip()
        if not linha:
            continue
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
    return inst

def custo_rota(r, d):
    return sum(d[r[k]][r[k + 1]] for k in range(len(r) - 1))

def custo_total(rotas: list[list], d: list[list]) -> int:
    return sum(custo_rota(r, d) for r in rotas)

def gravar_solucao(arquivo, grupo, inst, rotas):
    total = sum(custo_rota(r, inst["d"]) for r in rotas)
    with open(arquivo, "w", encoding="utf-8") as f:
        f.write(f"GRUPO {grupo}\nINSTANCIA {inst['nome']}\nCUSTO {total}\n")
        for r in rotas:
            f.write("ROTA " + " ".join(map(str, r)) + "\n")
    return total

# =================== FIM FUNÇÕES QUE NÃO FIZ ===================

def clarke_wright(inst: dict):
    d = inst["d"]
    dim = inst["dimensao"]
    rotas = []
    cargas = []
    rota_cliente = [-1] * dim

    for c in range(1, dim):
        rotas.append([c])
        cargas.append(inst["demanda"][c])
        rota_cliente[c] = c - 1

    economias = []
    for i in range(1, dim - 1):
        for j in range(i + 1, dim):
            econ = d[0][i] + d[0][j] - d[i][j]
            economias.append((i, j, econ))

    economias.sort(key=lambda x: x[2], reverse=True)

    for i, j, econ in economias:
        r1 = rota_cliente[i]
        r2 = rota_cliente[j]

        if r1 == r2:
            continue

        nova_carga = cargas[r1] + cargas[r2]
        if nova_carga > inst["capacidade"]:
            continue

        rotaA = rotas[r1]
        rotaB = rotas[r2]
        nova_rota = None

        if rotaA[-1] == i and rotaB[0] == j:
            nova_rota = rotaA + rotaB
        elif rotaB[-1] == j and rotaA[0] == i:
            nova_rota = rotaB + rotaA
        elif rotaA[0] == i and rotaB[0] == j:
            nova_rota = rotaA[::-1] + rotaB
        elif rotaA[-1] == i and rotaB[-1] == j:
            nova_rota = rotaA + rotaB[::-1]

        if nova_rota is not None:
            rotas[r1] = nova_rota
            cargas[r1] = nova_carga

            for cliente in rotaB:
                rota_cliente[cliente] = r1

            rotas[r2] = []
            cargas[r2] = 0

    rotas_finais = [[0] + r + [0] for r in rotas if len(r) > 0]
    return rotas_finais, [carga for carga in cargas if carga > 0]

def two_opt(rotas: list, inst: dict):
    d = inst["d"]
    for rota in rotas:

        melhorou = True
        tamanho = len(rota)
        while melhorou:
            melhorou = False
            for i in range(0, tamanho - 3):
                for j in range(i + 2, tamanho - 1):
                    custo_antigo = d[rota[i]][rota[i + 1]] + d[rota[j]][rota[j + 1]]
                    custo_novo = d[rota[i]][rota[j]] + d[rota[i + 1]][rota[j + 1]]
                    if custo_novo < custo_antigo:
                        rota[i + 1 : j + 1] = rota[i + 1 : j + 1][::-1]
                        melhorou = True


def realoc(rotas: list[list], cargas: list, inst: dict) -> bool:
    d = inst["d"]
    Q = inst["capacidade"]
    demandas = inst["demanda"]

    for i in range(len(rotas)):
        for k in range(1, len(rotas[i]) - 1):
            clienteA = rotas[i][k]
            qA = demandas[clienteA]
            ant_A = rotas[i][k - 1]
            prox_A = rotas[i][k + 1]

            economia_remocao = (d[ant_A][clienteA] + d[clienteA][prox_A]) - d[ant_A][
                prox_A
            ]

            for j in range(len(rotas)):
                if i == j:
                    continue
                if qA + cargas[j] > Q:
                    continue

                menor_gasto_ins = float("inf")
                melhor_pos = None

                for l in range(0, len(rotas[j]) - 1):
                    ant_B = rotas[j][l]
                    prox_B = rotas[j][l + 1]
                    gasto_ins = (d[ant_B][clienteA] + d[clienteA][prox_B]) - d[ant_B][
                        prox_B
                    ]

                    if gasto_ins < menor_gasto_ins:
                        menor_gasto_ins = gasto_ins
                        melhor_pos = l + 1

                economia_liquida = economia_remocao - menor_gasto_ins

                if economia_liquida > 0:
                    rotas[j].insert(melhor_pos, clienteA)
                    rotas[i].pop(k)
                    cargas[i] -= qA
                    cargas[j] += qA

                    if len(rotas[i]) == 2:
                        rotas.pop(i)
                        cargas.pop(i)

                    return True

    return False

def swap(rotas: list[list], cargas: list, inst: dict) -> bool:
    d = inst["d"]
    Q = inst["capacidade"]
    demandas = inst["demanda"]

    for i in range(len(rotas) - 1):
        for j in range(i + 1, len(rotas)):
            for k in range(1, len(rotas[i]) - 1):
                clienteA = rotas[i][k]
                prevA = rotas[i][k - 1]
                posA = rotas[i][k + 1]
                for l in range(1, len(rotas[j]) - 1):
                    clienteB = rotas[j][l]
                    prevB = rotas[j][l - 1]
                    posB = rotas[j][l + 1]

                    nova_carga_i = cargas[i] - demandas[clienteA] + demandas[clienteB]
                    nova_carga_j = cargas[j] - demandas[clienteB] + demandas[clienteA]

                    if nova_carga_i <= Q and nova_carga_j <= Q:
                        custo_antigo_i = d[prevA][clienteA] + d[clienteA][posA]
                        custo_antigo_j = d[prevB][clienteB] + d[clienteB][posB]

                        custo_novo_i = d[prevA][clienteB] + d[clienteB][posA]
                        custo_novo_j = d[prevB][clienteA] + d[clienteA][posB]

                        economia = (custo_antigo_i - custo_novo_i) + (
                            custo_antigo_j - custo_novo_j
                        )

                        if economia > 0:
                            rotas[i][k] = clienteB
                            rotas[j][l] = clienteA

                            cargas[i] = nova_carga_i
                            cargas[j] = nova_carga_j

                            return True

    return False

def busca_local(rotas: list, cargas: list, inst: dict):
    while True:
        two_opt(rotas, inst)
        if realoc(rotas, cargas, inst):
            continue
        if swap(rotas, cargas, inst):
            continue
        break

def aleatorizar(rotas: list[list], cargas: list, inst: dict, trocas: int = 3):
    demandas = inst["demanda"]
    Q = inst["capacidade"]

    for _ in range(trocas):
        qtd_rotas = len(rotas)
        if qtd_rotas <= 1:
            return False

        idx_1, idx_2 = random.sample(range(qtd_rotas), 2)
        rota_a = rotas[idx_1]
        rota_b = rotas[idx_2]

        if len(rota_a) <= 2 or len(rota_b) <= 2:
            continue

        i = random.randint(1, len(rota_a) - 2)
        j = random.randint(1, len(rota_b) - 2)

        clienteA = rota_a[i]
        clienteB = rota_b[j]

        nova_carga_i = cargas[idx_1] - demandas[clienteA] + demandas[clienteB]
        nova_carga_j = cargas[idx_2] - demandas[clienteB] + demandas[clienteA]

        if nova_carga_i <= Q and nova_carga_j <= Q:
            rota_a[i] = clienteB
            rota_b[j] = clienteA

            cargas[idx_1] = nova_carga_i
            cargas[idx_2] = nova_carga_j

    return True

entrada = "cvrp-n121-Q130.txt"
inst_infos = ler_instancia(f"inputs/{entrada}")

rotas, cargas = clarke_wright(inst_infos)
busca_local(rotas, cargas, inst_infos)

d = inst_infos["d"]

custo_atual = custo_total(rotas, d)

for i in range(2000):
    novas_rotas = copy.deepcopy(rotas)
    novas_cargas = copy.deepcopy(cargas)

    if aleatorizar(novas_rotas, novas_cargas, inst_infos):
        busca_local(novas_rotas, novas_cargas, inst_infos)
        custo_novo = custo_total(novas_rotas, d)

        print(f"[{i}] - > {custo_novo} | {custo_atual}")

        if custo_novo < custo_atual:
            rotas = novas_rotas
            cargas = novas_cargas
            custo_atual = custo_novo

gravar_solucao(f"outputs/out_{entrada}", "alisson", inst_infos, rotas)
