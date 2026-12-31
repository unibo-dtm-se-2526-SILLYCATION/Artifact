# Sillycation GUI design

## Visual identity

The **Ufficio oggetti imbarazzanti** theme treats each episode as a receipt for a memorable bad decision. The humor targets the incident. Instructions, validation feedback and permissions use direct language. The interface stays in Italian.

A monospaced header, dashed dividers, a serrated edge and a decorative barcode make the receipt recognizable. The total is an absurdity score out of five. Currency symbols and payment controls would imply a financial transaction, so the receipt uses points. A participant’s ranking total can exceed five because it adds completed episode scores.

## Shared styles

The [stylesheet](../sillycation/adapters/ui/assets/style.css) defines the shared palette and responsive layout. The [mascot](../sillycation/adapters/ui/assets/mascot.svg) and [trip illustration](../sillycation/adapters/ui/assets/holiday.svg) are local SVGs.

| Use | Value |
| --- | --- |
| Paper / surface | `#F7F7F2` / `#FFFFFF` |
| Ink / secondary | `#20221F` / `#62665B` |
| Primary accent | `#D6F55A` acid green with dark text |
| Secondary accents | `#3155D9` blue, `#FF765E` coral, `#E9E5FA` lilac |
| Border | `#DDDFD5`, 1 px, dashed on receipts |
| Heading font | Georgia, an expressive system serif available offline |
| Body font | Arial/Helvetica, system sans-serif |
| Receipt font | Courier New, system monospace |
| Radius | 8 px controls, 14 px panels, pill-shaped status badges |

Primary actions use dark text on acid green. Secondary controls use an outline. Text labels identify states independently of color. Keyboard users can skip to the main content and follow visible focus indicators. On narrow screens the sidebar becomes a horizontal menu and receipt cards stack vertically.

## Screen flow

- **I miei viaggi** provides entry points for creating a trip or joining by invitation code. **Archivio** keeps past trips separate.
- The trip dashboard brings together the group, episode register and ranking (FR-21). **La compagnia** shows membership and the creator’s invitation controls.
- **Condivisi**, **Da votare** and **Le mie bozze** separate shared episodes, outstanding votes and private drafts. Participants can review a draft before irreversible submission (FR-09–12).
- The receipt offers a single choice from 1 to 5 when the viewer is eligible. A confirmation precedes submission. The final score appears after voting closes (FR-13–16).
- **Classifica** preserves the positions and ties returned by the API. Completed and archived trips retain their final ranking (FR-17–20).

## Implementation choices

NiceGUI supports page functions, local callbacks and component-level CSS for the receipt layout. Streamlit also supports theming, but its script reruns and standard layout would require more custom work for these screens. The UI adapter uses HTTPX to consume the versioned REST API. Domain rules, authorization and ranking calculations remain on the server (NFR-08).

See the [requirements](requirements_specification_final.md), [workflow checks](frontend.md) and [setup instructions](../README.md).
