NAAM:          Regels - Import productieorders (OI_INPRO)
HOORT BIJ:     Skills/import-productieorders-oi-inpro.md

REGELS:
- Alleen de beheerder mag importeren.
- Een nieuwe import vervangt de hele vorige orderlijst.
- Status in OI_INPRO = voortgang van de order in Bemet:
  1 bezig met invoer, 2 calculatie wacht op afronding, 3 offertebrief,
  4 offerte meenemen, 5 orderbevestiging, 6 vrijgegeven voor productie,
  7 in productie gegeven, 8 productiepapieren geprint,
  9 product intern gereed/Exped., A nalevering verzorgen,
  B deelfactuur/nalevering, C afgesproken deellevering,
  D verzending compleet, E compleet gefactureerd, F beveiligd,
  H klaarzetten voor historie, I indirect, X productie afgesloten
- Orders met status 9, A, B, C, D, E, F, H, I en X worden bij de import
  weggelaten (die zijn gereed of afgesloten).
- Op de Orders-pagina wordt de Bemet-status niet getoond; in plaats
  daarvan staat de status uit de planning (Gepland, In productie,
  Gestopt, Order Gereed).
- Datum invoer is bij alle orders gevuld en is de start van de
  doorlooptijd in de PCE (start kan nooit vóór de datum invoer liggen).
- OI_INPRO bevat geen oude/afgesloten orders; daarvoor is er de
  aparte import Orderhistorie (DO_ORDER).
