from table import table

with (
    open("A.txt", "w") as a,
    open("B.txt", "w") as b,
    open("C.txt", "w") as c,
    open("P.txt", "w") as p,
    open("more.txt", "w") as m,
):
    from contextlib import redirect_stdout

    with redirect_stdout(a):
        table(
            "address",
            "n mode codec",
            "bpe snapshot resident @layout @pack @decode @nav @life",
        )
        table(
            "growth",
            "form policy",
            "stale holes moved rewritten snapshot @build @identify @rewrite @verify @life",
        )
    with redirect_stdout(b):
        table(
            "doors",
            "n width mode",
            "solutions nav header probes payload full partial @source @selected @setup @map @query @save @life size",
        )
        table("threads", "mode cap", "solved trials duplicate pending seen @cpu")
    with redirect_stdout(c):
        table(
            "translation",
            "kind mode",
            "correct proposed exact repairs pruned solved sources @placement @learn @build @query @save @life compressed raw size",
        )
    with redirect_stdout(p):
        table(
            "periods", "kind horizon mode", "p expanded @build @solve @save @life size"
        )
    with redirect_stdout(m):
        table("placement", "mode", "@allocate tested bytes_per_link size @nav @life")
        for k in ("dynamic", "dynamic-shift"):
            print(k)
            table(k, "mode", "probes short @setup @select @query @life size")
