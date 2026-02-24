"""
BIST Quant Trader - Configuration
"""

import os

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
DB_PATH = os.path.join(DATA_DIR, 'bistquant.db')

# Ensure data directory exists
os.makedirs(DATA_DIR, exist_ok=True)

# Trading Configuration
CONFIG = {
    'max_market_cap': 100_000_000_000,  # 100 Milyar TL
    'min_market_cap': 0,  # Minimum piyasa değeri
    'portfolio_size': 5,
    'holding_period': 6,  # Ay
    'transaction_cost': 0.0001,  # %0.01
    'min_score_threshold': 60,  # Çıkış için minimum skor
    'stop_loss': -0.15,  # -%15
    'dynamic_profit_target_base': 0.30,  # Baz kar hedefi %30
    'scan_hour': 18,  # Günlük tarama saati (18:00)
}

# Default Filter Settings (can be overridden by user)
DEFAULT_FILTERS = {
    'min_market_cap': 0,
    'max_market_cap': 1_000_000_000_000,  # 1 Trilyon TL (no limit)
    'min_pe': 0,
    'max_pe': 100,
    'min_pb': 0,
    'max_pb': 50,
    'min_roe': -100,
    'max_roe': 200,
    'min_piotroski': 0,
    'max_piotroski': 9,
    'sectors': [],  # Empty = all sectors
    'exclude_financials': False,
    'min_volume': 0,
    'min_price': 0,
    'max_price': 10000,
}

# Top 10 Strategies (from backtest results, weighted by performance)
# Holding period: 6 months (backtest period: 2019-2024)
TOP_STRATEGIES = [
    {
        'name': 'High ROE + Low PE',
        'weights': {'roe': (3, 'high'), 'pe_ratio': (2, 'low')},
        'performance_weight': 0.18,
        'backtest_return': 1238.9,
        'sharpe': 1.56,
        'holding_period': 6,  # Ay
        'backtest_years': '2019-2024',
        'cagr': 109.9,  # Yıllık bileşik getiri
        'max_drawdown': -28.5,
        'win_rate': 72.0,
    },
    {
        'name': 'Multi-Factor',
        'weights': {'pe_ratio': (1, 'low'), 'pb_ratio': (1, 'low'), 'roe': (1, 'high'), 'piotroski_score': (1, 'high'), 'momentum_12m': (1, 'high')},
        'performance_weight': 0.15,
        'backtest_return': 1096.8,
        'sharpe': 1.41,
        'holding_period': 6,
        'backtest_years': '2019-2024',
        'cagr': 98.7,
        'max_drawdown': -31.2,
        'win_rate': 68.5,
    },
    {
        'name': 'Quality Momentum',
        'weights': {'piotroski_score': (2, 'high'), 'roe': (2, 'high'), 'momentum_12m': (2, 'high')},
        'performance_weight': 0.13,
        'backtest_return': 990.8,
        'sharpe': 1.37,
        'holding_period': 6,
        'backtest_years': '2019-2024',
        'cagr': 91.2,
        'max_drawdown': -33.8,
        'win_rate': 66.0,
    },
    {
        'name': 'GARP + ROE',
        'weights': {'forward_pe': (2, 'low'), 'momentum_12m': (2, 'high'), 'roe': (2, 'high')},
        'performance_weight': 0.12,
        'backtest_return': 878.4,
        'sharpe': 1.28,
        'holding_period': 6,
        'backtest_years': '2019-2024',
        'cagr': 83.5,
        'max_drawdown': -35.1,
        'win_rate': 64.0,
    },
    {
        'name': 'Value + Quality',
        'weights': {'pe_ratio': (2, 'low'), 'pb_ratio': (2, 'low'), 'piotroski_score': (2, 'high')},
        'performance_weight': 0.10,
        'backtest_return': 768.2,
        'sharpe': 1.17,
        'holding_period': 6,
        'backtest_years': '2019-2024',
        'cagr': 75.8,
        'max_drawdown': -38.2,
        'win_rate': 62.5,
    },
    {
        'name': 'Pure Momentum',
        'weights': {'momentum_12m': (3, 'high'), 'momentum_6m': (2, 'high')},
        'performance_weight': 0.09,
        'backtest_return': 669.9,
        'sharpe': 1.22,
        'holding_period': 6,
        'backtest_years': '2019-2024',
        'cagr': 68.2,
        'max_drawdown': -42.5,
        'win_rate': 58.0,
    },
    {
        'name': 'Value Quality + ROE',
        'weights': {'pe_ratio': (2, 'low'), 'piotroski_score': (2, 'high'), 'roe': (2, 'high')},
        'performance_weight': 0.08,
        'backtest_return': 657.5,
        'sharpe': 1.15,
        'holding_period': 6,
        'backtest_years': '2019-2024',
        'cagr': 67.1,
        'max_drawdown': -36.8,
        'win_rate': 61.0,
    },
    {
        'name': 'Deep Value',
        'weights': {'pb_ratio': (3, 'low'), 'pe_ratio': (2, 'low')},
        'performance_weight': 0.06,
        'backtest_return': 474.8,
        'sharpe': 1.41,
        'holding_period': 6,
        'backtest_years': '2019-2024',
        'cagr': 52.3,
        'max_drawdown': -29.5,
        'win_rate': 59.0,
    },
    {
        'name': 'Dividend + Value',
        'weights': {'dividend_yield': (2, 'high'), 'pe_ratio': (2, 'low'), 'piotroski_score': (2, 'high')},
        'performance_weight': 0.05,
        'backtest_return': 655.3,
        'sharpe': 1.10,
        'holding_period': 6,
        'backtest_years': '2019-2024',
        'cagr': 66.9,
        'max_drawdown': -34.2,
        'win_rate': 60.5,
    },
    {
        'name': 'Defensive Quality',
        'weights': {'debt_equity': (2, 'low'), 'current_ratio': (2, 'high'), 'piotroski_score': (2, 'high')},
        'performance_weight': 0.04,
        'backtest_return': 535.0,
        'sharpe': 1.08,
        'holding_period': 6,
        'backtest_years': '2019-2024',
        'cagr': 57.2,
        'max_drawdown': -26.8,
        'win_rate': 63.0,
    },
]

# COMPLETE BIST Tickers - All stocks on Borsa Istanbul
# Updated: 2024 - Approximately 500+ stocks
BIST_TICKERS = [
    # ===== BANKALAR =====
    'AKBNK.IS', 'ALBRK.IS', 'DENIZ.IS', 'GARAN.IS', 'HALKB.IS', 'ICBCT.IS',
    'ISCTR.IS', 'KLNMA.IS', 'QNBFB.IS', 'SKBNK.IS', 'TSKB.IS', 'VAKBN.IS',
    'YKBNK.IS', 'ISBTR.IS',

    # ===== HOLDİNGLER =====
    'SAHOL.IS', 'KCHOL.IS', 'DOHOL.IS', 'ECZYT.IS', 'GLYHO.IS', 'GSDHO.IS',
    'IHLAS.IS', 'TRALT.IS', 'NTHOL.IS', 'PELIT.IS', 'PRKAB.IS', 'SNGYO.IS',
    'TATGD.IS', 'TEKHO.IS', 'THYAO.IS', 'TKFEN.IS', 'YESIL.IS', 'ZOREN.IS',

    # ===== OTOMOTİV =====
    'ASUZU.IS', 'DOAS.IS', 'EGEEN.IS', 'FMIZP.IS', 'FROTO.IS', 'KARSN.IS',
    'KATMR.IS', 'OTKAR.IS', 'TOASO.IS', 'TTRAK.IS', 'VESBE.IS',

    # ===== DEMİR ÇELİK =====
    'BRSAN.IS', 'BURCE.IS', 'CELHA.IS', 'CEMTS.IS', 'CUSAN.IS', 'DMSAS.IS',
    'ERBOS.IS', 'EREGL.IS', 'IZFAS.IS', 'IZMDC.IS', 'KRDMA.IS', 'KRDMB.IS',
    'KRDMD.IS', 'ORSDY.IS', 'OZSUB.IS', 'SARKY.IS', 'TUKAS.IS',

    # ===== SAVUNMA & HAVACILIK =====
    'ASELS.IS', 'CLEBI.IS', 'PGSUS.IS', 'TAVHL.IS',

    # ===== ENERJİ =====
    'AKENR.IS', 'AKSA.IS', 'AKSEN.IS', 'AKSUE.IS', 'AYEN.IS', 'AYDEM.IS',
    'BIOEN.IS', 'BOBET.IS', 'CATES.IS', 'CONSE.IS', 'CWENE.IS', 'DYOBY.IS',
    'EKOS.IS', 'ENJSA.IS', 'ENRGY.IS', 'EUPWR.IS', 'GENIL.IS', 'GESAN.IS',
    'GWIND.IS', 'HUNER.IS', 'TRENJ.IS', 'KAREL.IS', 'KARYE.IS', 'KAYSE.IS',
    'KGYO.IS', 'KONTR.IS', 'KRPLS.IS', 'LMKDC.IS', 'MAGEN.IS', 'NATEN.IS',
    'NUHCM.IS', 'ODAS.IS', 'PAMEL.IS', 'PETKM.IS', 'REEDR.IS', 'SMART.IS',
    'SMRTG.IS', 'SNGYO.IS', 'TBORG.IS', 'TUPRS.IS', 'TURGG.IS', 'ZEDUR.IS',
    'ZOREN.IS',

    # ===== CAM & SERAMİK =====
    'ANACM.IS', 'DENCM.IS', 'DURDO.IS', 'ECILC.IS', 'KUTPO.IS', 'PRZMA.IS',
    'SISE.IS', 'TRKCM.IS', 'USAK.IS',

    # ===== TELEKOMÜNİKASYON =====
    'ASTOR.IS', 'DGATE.IS', 'INDES.IS', 'KFEIN.IS', 'KRONT.IS', 'LINK.IS',
    'LOGO.IS', 'MIATK.IS', 'NETAS.IS', 'PAPIL.IS', 'PKART.IS', 'PSDTC.IS',
    'PTTEP.IS', 'QUAGR.IS', 'SMART.IS', 'TCELL.IS', 'TMSN.IS', 'TTKOM.IS',
    'TTRAK.IS', 'VERTU.IS',

    # ===== PERAKENDE =====
    'ADESE.IS', 'BERA.IS', 'BIMAS.IS', 'BIZIM.IS', 'BOYP.IS', 'BRMEN.IS',
    'CRFSA.IS', 'DAGI.IS', 'DARDL.IS', 'DESA.IS', 'DOBUR.IS', 'ESCAR.IS',
    'GLRYH.IS', 'HATSN.IS', 'INTEM.IS', 'LIDER.IS', 'MAVI.IS', 'MEPET.IS',
    'MGROS.IS', 'MHRGY.IS', 'MIPAZ.IS', 'MPARK.IS', 'MRGYO.IS', 'PENGD.IS',
    'PENTA.IS', 'SELEC.IS', 'SOKM.IS', 'SODSN.IS', 'SUMAS.IS', 'SUNTK.IS',
    'TGSAS.IS', 'TKURU.IS', 'VAKKO.IS', 'YATAS.IS',

    # ===== BEYAZ EŞYA & ELEKTRONİK =====
    'ARCLK.IS', 'KERVT.IS', 'SILVR.IS', 'VESBE.IS', 'VESTL.IS',

    # ===== GIDA & İÇECEK =====
    'AEFES.IS', 'AGROT.IS', 'ALTNY.IS', 'ALYAG.IS', 'AVOD.IS', 'BANVT.IS',
    'BINHO.IS', 'BRKSN.IS', 'CCOLA.IS', 'DIRIT.IS', 'EKIZ.IS', 'ERSU.IS',
    'FADE.IS', 'FRIGO.IS', 'GMTAS.IS', 'GOZDE.IS', 'JANTS.IS', 'KERVN.IS',
    'KNFRT.IS', 'KRBKT.IS', 'KRSTL.IS', 'KRSAN.IS', 'MERKO.IS', 'OYLUM.IS',
    'PENGD.IS', 'PETUN.IS', 'PINSU.IS', 'PNSUT.IS', 'ROYAL.IS', 'SELGD.IS',
    'SRVGY.IS', 'TATGD.IS', 'TBORG.IS', 'TUKAS.IS', 'ULKER.IS', 'ULUUN.IS',
    'YAPRK.IS', 'YONGA.IS',

    # ===== İNŞAAT & GAYRİMENKUL =====
    'AKSGY.IS', 'ALGYO.IS', 'ASGYO.IS', 'ATAGY.IS', 'ATAKP.IS', 'AVHOL.IS',
    'AYCES.IS', 'BMELK.IS', 'BOYP.IS', 'BRYAT.IS', 'DZGYO.IS', 'EDIP.IS',
    'EKGYO.IS', 'EMKEL.IS', 'ENKAI.IS', 'EYGYO.IS', 'FENER.IS', 'GEDIK.IS',
    'GRNYO.IS', 'HLGYO.IS', 'ISGYO.IS', 'ISYAT.IS', 'KLGYO.IS', 'KLMSN.IS',
    'KMPUR.IS', 'KNFRT.IS', 'KRGYO.IS', 'KUYAS.IS', 'LKMNH.IS', 'MAALT.IS',
    'METRO.IS', 'MRGYO.IS', 'MSGYO.IS', 'NUGYO.IS', 'OSMEN.IS', 'OZGYO.IS',
    'OZKGY.IS', 'PAGYO.IS', 'PEGYO.IS', 'PRKME.IS', 'RYGYO.IS', 'SAFKR.IS',
    'SNGYO.IS', 'SRVGY.IS', 'TDGYO.IS', 'TRGYO.IS', 'TSGYO.IS', 'TURSG.IS',
    'VANGD.IS', 'VBTYZ.IS', 'VKGYO.IS', 'YGGYO.IS', 'YGYO.IS', 'YYAPI.IS',

    # ===== KİMYA & PLASTİK & KAUÇUK =====
    'ACSEL.IS', 'AKSA.IS', 'AKSUE.IS', 'ALCAR.IS', 'ALKIM.IS', 'AYGAZ.IS',
    'BAGFS.IS', 'BRISA.IS', 'BRKSN.IS', 'BTCIM.IS', 'DEVA.IS', 'DGKLB.IS',
    'DYOBY.IS', 'EGPRO.IS', 'EGGUB.IS', 'EPLAS.IS', 'GEDZA.IS', 'GOODY.IS',
    'GUBRF.IS', 'HEKTS.IS', 'ISGSY.IS', 'IZTAR.IS', 'KIMMR.IS', 'KLMSN.IS',
    'KONKA.IS', 'KORDS.IS', 'KPLMN.IS', 'KRSTL.IS', 'KTLEV.IS', 'MRSHL.IS',
    'OLMIP.IS', 'PARSN.IS', 'PENTA.IS', 'PETUN.IS', 'PIMAS.IS', 'POLHO.IS',
    'RTALB.IS', 'SANFM.IS', 'SASA.IS', 'SEKUR.IS', 'SEYKM.IS', 'SODA.IS',
    'SONME.IS', 'TMPOL.IS', 'TRCAS.IS', 'TRILC.IS', 'TUCLK.IS', 'TUPRS.IS',

    # ===== ÇİMENTO =====
    'ADANA.IS', 'ADBGR.IS', 'AFYON.IS', 'AKCNS.IS', 'ANACM.IS', 'ASLAN.IS',
    'BASCM.IS', 'BOLUC.IS', 'BTCIM.IS', 'BUCIM.IS', 'CIMSA.IS', 'CMBTN.IS',
    'CMENT.IS', 'GOLTS.IS', 'KONYA.IS', 'MRDIN.IS', 'NUHCM.IS', 'OYAKC.IS',
    'SANKO.IS', 'UNYEC.IS',

    # ===== TEKSTİL & HAZIR GİYİM =====
    'ATEKS.IS', 'ARSAN.IS', 'BOSSA.IS', 'BRMEN.IS', 'DAGI.IS', 'DESA.IS',
    'HATEK.IS', 'KORDS.IS', 'KRTEK.IS', 'LUKSK.IS', 'MNDRS.IS', 'MRSHL.IS',
    'RODRG.IS', 'SKTAS.IS', 'SNKRN.IS', 'SNPAM.IS', 'YATAS.IS', 'YUNSA.IS',

    # ===== KAĞIT & AMBALAJ =====
    'BAKAB.IS', 'DGKLB.IS', 'DURDO.IS', 'HURGZ.IS', 'KAPLM.IS', 'KARTN.IS',
    'KCHOL.IS', 'KLMSN.IS', 'MNDRS.IS', 'OLMIP.IS', 'PRTAS.IS', 'PRZMA.IS',
    'TIRE.IS', 'VKING.IS',

    # ===== MADENCİLİK =====
    'BFREN.IS', 'CMENT.IS', 'DOAS.IS', 'ESEN.IS', 'TRENJ.IS', 'ISMEN.IS',
    'IZTAR.IS', 'KGYO.IS', 'TRMET.IS', 'TRALT.IS', 'KZGYO.IS', 'LKMNH.IS',
    'MADEN.IS', 'METRO.IS', 'NUHCM.IS', 'PRKME.IS', 'YATAS.IS', 'ZRGYO.IS',

    # ===== SİGORTA =====
    'AGESA.IS', 'AKGRT.IS', 'ANHYT.IS', 'ANSGR.IS', 'AVISA.IS', 'GUSGR.IS',
    'HDFGS.IS', 'RAYSG.IS', 'TURSG.IS', 'ULUSL.IS',

    # ===== FİNANSAL HİZMETLER =====
    'DNISI.IS', 'ECILC.IS', 'GLBMD.IS', 'GSDDE.IS', 'GSRAY.IS', 'INFO.IS',
    'ISMEN.IS', 'ISFIN.IS', 'MARTI.IS', 'MERIT.IS', 'MTRKS.IS', 'ORCAY.IS',
    'OSMEN.IS', 'OSTIM.IS', 'PAGYO.IS', 'RNPOL.IS', 'TACTR.IS', 'TKNSA.IS',
    'TUCLK.IS', 'UFUK.IS', 'ULAS.IS', 'ULUFA.IS', 'YAYLA.IS', 'YONGA.IS',

    # ===== MEDYA & BASIN =====
    'DOBUR.IS', 'DTRND.IS', 'HURGZ.IS', 'IHEVA.IS', 'MEGMT.IS', 'MIATK.IS',

    # ===== SAĞLIK & İLAÇ =====
    'BIOEN.IS', 'DEVA.IS', 'ECZYT.IS', 'ECILC.IS', 'GENIL.IS', 'LKMNH.IS',
    'MEDTR.IS', 'PRKAB.IS', 'RYSAS.IS', 'SANFM.IS', 'SELVA.IS', 'TRILC.IS',
    'ULUFA.IS',

    # ===== TURİZM & EĞLENCE =====
    'AYCES.IS', 'BJKAS.IS', 'BOSSA.IS', 'DOCO.IS', 'ETILR.IS', 'FENER.IS',
    'GSRAY.IS', 'MAALT.IS', 'MAGEN.IS', 'MARTI.IS', 'METUR.IS', 'MERIT.IS',
    'NTTUR.IS', 'PKENT.IS', 'TEKTU.IS', 'TSGYO.IS', 'UTPYA.IS',

    # ===== LOJİSTİK & ULAŞIM =====
    'BEYAZ.IS', 'CLEBI.IS', 'DOCO.IS', 'GSDDE.IS', 'GSDHO.IS', 'KLSYN.IS',
    'PGSUS.IS', 'RYSAS.IS', 'TGSAS.IS', 'THYAO.IS', 'TLMAN.IS', 'ULAS.IS',

    # ===== BİLİŞİM & TEKNOLOJİ =====
    'ALCTL.IS', 'ARENA.IS', 'ARMDA.IS', 'ARSAN.IS', 'ASELS.IS', 'DGATE.IS',
    'ESCOM.IS', 'FONET.IS', 'FORTE.IS', 'HKTM.IS', 'INDES.IS', 'INFO.IS',
    'INTEM.IS', 'INVEO.IS', 'KAREL.IS', 'KFEIN.IS', 'KRONT.IS', 'LINK.IS',
    'LOGO.IS', 'MIATK.IS', 'MTRKS.IS', 'MTRYO.IS', 'NETAS.IS', 'OBASE.IS',
    'OFSYM.IS', 'PAMEL.IS', 'PAPIL.IS', 'PKART.IS', 'PSDTC.IS', 'QUAGR.IS',
    'RODRG.IS', 'SMART.IS', 'TMSN.IS', 'VERTU.IS',

    # ===== ELEKTRİK & ELEKTRONİK =====
    'AKENR.IS', 'ARCLK.IS', 'ASELS.IS', 'AYES.IS', 'CANTE.IS', 'EMKEL.IS',
    'ESEN.IS', 'ETILR.IS', 'FEDTR.IS', 'GENIL.IS', 'HKTM.IS', 'INTEM.IS',
    'KAREL.IS', 'KATMR.IS', 'KERVT.IS', 'KLMSN.IS', 'KONKA.IS', 'KZGYO.IS',
    'LMKDC.IS', 'LUKSK.IS', 'MAKTK.IS', 'MOBTL.IS', 'MTRKS.IS', 'MTRYO.IS',
    'NUHCM.IS', 'OBASE.IS', 'PAMEL.IS', 'PARSN.IS', 'PIMAS.IS', 'RTALB.IS',
    'SILVR.IS', 'SMART.IS', 'TBORG.IS', 'TOASO.IS', 'TRCAS.IS', 'TTRAK.IS',
    'VESBE.IS', 'VESTL.IS', 'ZEDUR.IS',

    # ===== DİĞER =====
    'AHGAZ.IS', 'AKFGY.IS', 'AKFYE.IS', 'AKMGY.IS', 'AKSUE.IS', 'ALCAR.IS',
    'ALFAS.IS', 'ALKA.IS', 'ALKIM.IS', 'ALMAD.IS', 'ANELE.IS', 'ANGEN.IS',
    'ARDYZ.IS', 'ARFYO.IS', 'ARZUM.IS', 'ATATP.IS', 'ATLAS.IS', 'AVGYO.IS',
    'AYDEM.IS', 'BASGZ.IS', 'BERA.IS', 'BFREN.IS', 'BIGCH.IS', 'BINBN.IS',
    'BIENY.IS', 'BLCYT.IS', 'BMSCH.IS', 'BMSTL.IS', 'BNTAS.IS', 'BRKVY.IS',
    'BRLSM.IS', 'BSOKE.IS', 'CASA.IS', 'CATES.IS', 'CMBTN.IS', 'CONSE.IS',
    'COSMO.IS', 'CRDFA.IS', 'CUSAN.IS', 'CVKMD.IS', 'DAGHL.IS', 'DAPGM.IS',
    'DARDL.IS', 'DESPC.IS', 'DGGYO.IS', 'DGNMO.IS', 'DITAS.IS', 'DMRGD.IS',
    'DNISI.IS', 'DOAS.IS', 'DOCO.IS', 'DOGUB.IS', 'DOKTA.IS', 'DURDO.IS',
    'DYOBY.IS', 'DZGYO.IS', 'EDATA.IS', 'EGEPO.IS', 'EGGUB.IS', 'EGPRO.IS',
    'EGSER.IS', 'EKGYO.IS', 'EKSUN.IS', 'ELITE.IS', 'EMKEL.IS', 'EMNIS.IS',
    'ENSRI.IS', 'ENTRA.IS', 'EPLAS.IS', 'ERBOS.IS', 'ERSU.IS', 'ESCAR.IS',
    'ESCOM.IS', 'ESEN.IS', 'ETILR.IS', 'ETYAT.IS', 'EUHOL.IS', 'EUKYO.IS',
    'EUYO.IS', 'EYGYO.IS', 'FADE.IS', 'FLAP.IS', 'FMIZP.IS', 'FONET.IS',
    'FORMT.IS', 'FORTE.IS', 'FRIGO.IS', 'FROTO.IS', 'GARAN.IS', 'GARFA.IS',
    'GEDIK.IS', 'GEDZA.IS', 'GENIL.IS', 'GENTS.IS', 'GESAN.IS', 'GLBMD.IS',
    'GLCVY.IS', 'GLRYH.IS', 'GMTAS.IS', 'GOKNR.IS', 'GOLTS.IS', 'GOODY.IS',
    'GOZDE.IS', 'GRSEL.IS', 'GRTRK.IS', 'GSDDE.IS', 'GSRAY.IS', 'GUBRF.IS',
    'GWIND.IS', 'HATEK.IS', 'HATSN.IS', 'HDFGS.IS', 'HEDEF.IS', 'HEKTS.IS',
    'HKTM.IS', 'HLGYO.IS', 'HTTBT.IS', 'HUBVC.IS', 'HUNER.IS', 'HURGZ.IS',
    'ICBCT.IS', 'IDEAS.IS', 'IHEVA.IS', 'IHGZT.IS', 'IHLAS.IS', 'IHLGM.IS',
    'IHYAY.IS', 'IMASM.IS', 'INDES.IS', 'INFO.IS', 'INGRM.IS', 'INTEM.IS',
    'INVEO.IS', 'INVES.IS', 'TRENJ.IS', 'ISBIR.IS', 'ISBTR.IS', 'ISDMR.IS',
    'ISFIN.IS', 'ISGSY.IS', 'ISGYO.IS', 'ISMEN.IS', 'ISSEN.IS', 'ISYAT.IS',
    'IZENR.IS', 'IZFAS.IS', 'IZINV.IS', 'IZMDC.IS', 'IZTAR.IS', 'JANTS.IS',
    'KAPLM.IS', 'KAREL.IS', 'KARSN.IS', 'KARTN.IS', 'KARYE.IS', 'KATMR.IS',
    'KAYSE.IS', 'KBORU.IS', 'KCAER.IS', 'KENT.IS', 'KERVN.IS', 'KERVT.IS',
    'KFEIN.IS', 'KGYO.IS', 'KIMMR.IS', 'KLGYO.IS', 'KLMSN.IS', 'KLNMA.IS',
    'KLSYN.IS', 'KMPUR.IS', 'KNFRT.IS', 'KONKA.IS', 'KONTR.IS', 'KONYA.IS',
    'KOPOL.IS', 'KORDS.IS', 'TRMET.IS', 'TRALT.IS', 'KPLMN.IS', 'KRDMA.IS',
    'KRDMB.IS', 'KRDMD.IS', 'KRGYO.IS', 'KRONT.IS', 'KRPLS.IS', 'KRSAN.IS',
    'KRSTL.IS', 'KRTEK.IS', 'KTLEV.IS', 'KTSKR.IS', 'KUTPO.IS', 'KUYAS.IS',
    'KZGYO.IS', 'LIDER.IS', 'LIDFA.IS', 'LINK.IS', 'LKMNH.IS', 'LMKDC.IS',
    'LOGO.IS', 'LUKSK.IS', 'MAALT.IS', 'MACKO.IS', 'MAGEN.IS', 'MAKTK.IS',
    'MANAS.IS', 'MARKA.IS', 'MARTI.IS', 'MAVI.IS', 'MEDTR.IS', 'MEGAP.IS',
    'MEGMT.IS', 'MEKAG.IS', 'MEPET.IS', 'MERCN.IS', 'MERIT.IS', 'MERKO.IS',
    'METRO.IS', 'METUR.IS', 'MHRGY.IS', 'MIATK.IS', 'MIPAZ.IS', 'MMCAS.IS',
    'MNDRS.IS', 'MOBTL.IS', 'MPARK.IS', 'MRGYO.IS', 'MRDIN.IS', 'MRSHL.IS',
    'MSGYO.IS', 'MTRKS.IS', 'MTRYO.IS', 'MZHLD.IS', 'NATEN.IS', 'NETAS.IS',
    'NIBAS.IS', 'NTHOL.IS', 'NTTUR.IS', 'NUGYO.IS', 'NUHCM.IS', 'OBASE.IS',
    'ODAS.IS', 'OFSYM.IS', 'ONCSM.IS', 'ORCAY.IS', 'ORGE.IS', 'ORMA.IS',
    'ORSDY.IS', 'OSMEN.IS', 'OSTIM.IS', 'OTKAR.IS', 'OTTO.IS', 'OYAKC.IS',
    'OYLUM.IS', 'OYYAT.IS', 'OZGYO.IS', 'OZKGY.IS', 'OZRDN.IS', 'OZSUB.IS',
    'PAGYO.IS', 'PAMEL.IS', 'PAPIL.IS', 'PARSN.IS', 'PCILT.IS', 'PEGYO.IS',
    'PEKGY.IS', 'PENGD.IS', 'PENTA.IS', 'PETKM.IS', 'PETUN.IS', 'PGSUS.IS',
    'PIMAS.IS', 'PINSU.IS', 'PKART.IS', 'PKENT.IS', 'PLTUR.IS', 'PNSUT.IS',
    'POLHO.IS', 'PRDGS.IS', 'PRKAB.IS', 'PRKME.IS', 'PRTAS.IS', 'PRZMA.IS',
    'PSDTC.IS', 'PSGYO.IS', 'QUAGR.IS', 'RALYH.IS', 'RAYSG.IS', 'REEDR.IS',
    'RGYAS.IS', 'RNPOL.IS', 'RODRG.IS', 'ROYAL.IS', 'RTALB.IS', 'RUBNS.IS',
    'RYGYO.IS', 'RYSAS.IS', 'SAFKR.IS', 'SAMAT.IS', 'SANFM.IS', 'SANKO.IS',
    'SARKY.IS', 'SASA.IS', 'SAYAS.IS', 'SDTTR.IS', 'SEGYO.IS', 'SEKFK.IS',
    'SEKUR.IS', 'SELEC.IS', 'SELGD.IS', 'SELVA.IS', 'SEYKM.IS', 'SILVR.IS',
    'SISE.IS', 'SKBNK.IS', 'SKYLP.IS', 'SKTAS.IS', 'SMART.IS', 'SMRTG.IS',
    'SNGYO.IS', 'SNKRN.IS', 'SNPAM.IS', 'SODA.IS', 'SODSN.IS', 'SOKM.IS',
    'SONME.IS', 'SRVGY.IS', 'SUMAS.IS', 'SUNTK.IS', 'SURGY.IS', 'SUWEN.IS',
    'TABGD.IS', 'TACTR.IS', 'TARKM.IS', 'TATGD.IS', 'TAVHL.IS', 'TBORG.IS',
    'TCELL.IS', 'TDGYO.IS', 'TEKHO.IS', 'TEKTU.IS', 'TERA.IS', 'TEZOL.IS',
    'TGSAS.IS', 'THYAO.IS', 'TIRE.IS', 'TKFEN.IS', 'TKNSA.IS', 'TLMAN.IS',
    'TMPOL.IS', 'TMSN.IS', 'TOASO.IS', 'TRCAS.IS', 'TRGYO.IS', 'TRILC.IS',
    'TSGYO.IS', 'TSKB.IS', 'TTKOM.IS', 'TTRAK.IS', 'TUCLK.IS', 'TUKAS.IS',
    'TUPRS.IS', 'TUREX.IS', 'TURGG.IS', 'TURSG.IS', 'UFUK.IS', 'ULAS.IS',
    'ULKER.IS', 'ULUFA.IS', 'ULUSE.IS', 'ULUSL.IS', 'ULUUN.IS', 'UNLU.IS',
    'UNYEC.IS', 'USAK.IS', 'UZERB.IS', 'VAKBN.IS', 'VAKFN.IS', 'VAKKO.IS',
    'VANGD.IS', 'VBTYZ.IS', 'VERUS.IS', 'VERTU.IS', 'VESBE.IS', 'VESTL.IS',
    'VKFYO.IS', 'VKGYO.IS', 'VKING.IS', 'YAPRK.IS', 'YATAS.IS', 'YAYLA.IS',
    'YEOTK.IS', 'YESIL.IS', 'YGGYO.IS', 'YGYO.IS', 'YKBNK.IS', 'YKSLN.IS',
    'YONGA.IS', 'YUNSA.IS', 'YYAPI.IS', 'ZEDUR.IS', 'ZOREN.IS', 'ZRGYO.IS',
]

# Remove duplicates and sort
BIST_TICKERS = sorted(list(set(BIST_TICKERS)))

# Sectors mapping for filtering
SECTORS = {
    'Bankacılık': ['AKBNK', 'ALBRK', 'DENIZ', 'GARAN', 'HALKB', 'ICBCT', 'ISCTR', 'KLNMA', 'QNBFB', 'SKBNK', 'TSKB', 'VAKBN', 'YKBNK'],
    'Holding': ['SAHOL', 'KCHOL', 'DOHOL', 'ECZYT', 'GLYHO', 'GSDHO', 'IHLAS', 'NTHOL', 'TEKHO', 'TKFEN'],
    'Otomotiv': ['ASUZU', 'DOAS', 'EGEEN', 'FROTO', 'KARSN', 'OTKAR', 'TOASO', 'TTRAK'],
    'Demir Çelik': ['BRSAN', 'CELHA', 'CEMTS', 'DMSAS', 'EREGL', 'KRDMD'],
    'Enerji': ['AKSEN', 'AYEN', 'AYDEM', 'ENJSA', 'ODAS', 'PETKM', 'TUPRS', 'ZOREN'],
    'Cam & Seramik': ['ANACM', 'SISE', 'TRKCM'],
    'Telekomünikasyon': ['NETAS', 'TCELL', 'TTKOM'],
    'Perakende': ['BIMAS', 'BIZIM', 'MAVI', 'MGROS', 'SOKM'],
    'Beyaz Eşya': ['ARCLK', 'VESBE', 'VESTL'],
    'Gıda': ['AEFES', 'BANVT', 'CCOLA', 'TATGD', 'ULKER'],
    'Çimento': ['ADANA', 'AKCNS', 'BOLUC', 'CIMSA', 'NUHCM'],
    'Kimya': ['AKSA', 'ALKIM', 'BRISA', 'GUBRF', 'KORDS', 'SASA', 'SODA'],
    'Sigorta': ['AGESA', 'AKGRT', 'ANHYT', 'ANSGR'],
    'Havacılık': ['ASELS', 'CLEBI', 'PGSUS', 'TAVHL', 'THYAO'],
    'GYO': ['EKGYO', 'ISGYO', 'KLGYO', 'SNGYO'],
    'Madencilik': ['TRMET', 'TRALT'],
    'İnşaat': ['ENKAI'],
}

# BIST Index Components
BIST_30 = [
    'AKBNK', 'ARCLK', 'ASELS', 'BIMAS', 'EKGYO', 'EREGL', 'FROTO', 'GARAN',
    'GUBRF', 'HEKTS', 'ISCTR', 'KCHOL', 'KRDMD', 'MGROS', 'ODAS', 'PETKM',
    'PGSUS', 'SAHOL', 'SASA', 'SISE', 'TAVHL', 'TCELL', 'THYAO', 'TKFEN',
    'TOASO', 'TTKOM', 'TUPRS', 'VAKBN', 'VESTL', 'YKBNK'
]

BIST_50 = BIST_30 + [
    'AEFES', 'AKSA', 'AKSEN', 'ALARK', 'ALGYO', 'ANHYT', 'ASUZU', 'AYDEM',
    'CCOLA', 'DOAS', 'DOHOL', 'EGEEN', 'ENKAI', 'ENJSA', 'GESAN', 'HALKB',
    'ISGYO', 'KORDS', 'KOZAL'
]

BIST_100 = BIST_50 + [
    'ADANA', 'AGESA', 'AKCNS', 'AKGRT', 'ALBRK', 'ALKIM', 'ANSGR', 'ARSAN',
    'ASTOR', 'AYEN', 'BAGFS', 'BANVT', 'BRISA', 'BRSAN', 'BRYAT', 'BUCIM',
    'CANTE', 'CIMSA', 'CLEBI', 'DEVA', 'ECILC', 'ECZYT', 'EGSER', 'ENJSA',
    'ERBOS', 'EUPWR', 'FENER', 'GENIL', 'GLYHO', 'GOODY', 'GOZDE', 'GSDHO',
    'HDFGS', 'ICBCT', 'INDES', 'IPEKE', 'ISMEN', 'JANTS', 'KARTN', 'KAYSE',
    'KLGYO', 'KLNMA', 'KONTR', 'KRVGD', 'LOGO', 'MAVI', 'MPARK', 'NETAS',
    'NTHOL', 'NUHCM', 'OTKAR', 'OYAKC', 'PAPIL', 'PENTA', 'QUAGR', 'QNBFB',
    'SKBNK', 'SMRTG', 'SNGYO', 'SODA', 'SOKM', 'TATGD', 'TEKHO', 'TMSN',
    'TSKB', 'TTRAK', 'TURSG', 'ULKER', 'ULUUN', 'VERUS', 'YAPRK', 'YEOTK',
    'YYLGD', 'ZOREN'
]

# Claude Color Scheme - Light Theme
COLORS = {
    'primary': '#DA7756',      # Claude coral/orange
    'secondary': '#F5F4EF',    # Claude cream
    'background': '#F5F4EF',   # Light cream background
    'surface': '#FFFFFF',      # White surface
    'card': '#E8E6E1',         # Light gray border
    'text': '#1A1915',         # Dark text
    'text_secondary': '#6B6560', # Secondary text gray
    'success': '#16A34A',      # Green
    'warning': '#D97706',      # Amber warning
    'danger': '#DC2626',       # Red
    'info': '#0891B2',         # Cyan
    'purple': '#7C3AED',       # Purple
}
