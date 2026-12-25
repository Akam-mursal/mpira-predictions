"""Individually checked public-domain or CC0 team crests from Wikimedia Commons."""

BASE = "https://upload.wikimedia.org/wikipedia/commons/"

CRESTS = {
    "1. FC Heidenheim 1846": "9/9d/1._FC_Heidenheim_1846.svg",
    "1. FC Kaiserslautern": "d/d3/Logo_1_FC_Kaiserslautern.svg",
    "1. FC Magdeburg": "8/84/1._FC_Magdeburg.svg",
    "1. FC Nürnberg": "f/fa/1._FC_N%C3%BCrnberg_logo.svg",
    "1. FSV Mainz 05": "9/9e/Logo_Mainz_05.svg",
    "Borussia Dortmund": "6/67/Borussia_Dortmund_logo.svg",
    "Como 1907": "9/99/Calcio_Como_-_logo_%28Italy%2C_2019-%29.svg",
    "DSC Arminia Bielefeld": "f/fd/Arminia_Bielefeld_Logo_2021%E2%80%93.svg",
    "Dynamo Dresden": "e/e1/Logo_SG_Dynamo_Dresden_neu.svg",
    "Energie Cottbus": "5/55/Logo_Energie_Cottbus.svg",
    "FC Schalke 04": "9/97/FC_Schalke_04_Logo.png",
    "FC St. Pauli": "b/b3/Fc_st_pauli_logo.svg",
    "Galatasaray Istanbul": "0/07/Galatasaray_S.K._Logo_2026_5-stars.svg",
    "Hamburger SV": "f/f7/Hamburger_SV_logo.svg",
    "Hannover 96": "c/cd/Hannover_96_Logo.svg",
    "Holstein Kiel": "3/30/Holstein_Kiel_Logo.svg",
    "Karlsruher SC": "c/c8/Karlsruher_SC_Logo_2.svg",
    "SC Paderborn 07": "e/e3/SC_Paderborn_07_Logo.svg",
    "SV 07 Elversberg": "3/35/SV_Elversberg_Logo.svg",
    "SV Darmstadt 98": "e/e5/SV_Darmstadt_98_Logo.svg",
    "SV Werder Bremen": "b/be/SV-Werder-Bremen-Logo.svg",
    "Slovan Bratislava": "0/01/SK_Slovan_Bratislava_logo.svg",
    "VfL Osnabrück": "4/4e/VfL_Osnabrueck_Logo_2021%E2%80%93.svg",
    "VfL Wolfsburg": "c/c5/VfL_Wolfsburg_logo_2026.svg",
}


def for_teams(teams):
    return {name: BASE + CRESTS[name] for name in teams if name in CRESTS}
