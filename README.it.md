<img src="custom_components/lef_lighting/brand/icon.png" width="88" alt="LEF Lighting BLE">

# LEF Lighting BLE per Home Assistant

Integrazione non ufficiale per controllare via Bluetooth Low Energy un dimmer LED monocolore LEF Lighting / Newlab. Espone una luce con accensione, spegnimento, luminosità e lettura dello stato. Il controllo è locale e usa l’adattatore Bluetooth di Home Assistant o un proxy BLE che supporta le connessioni attive.

Progetto indipendente, senza affiliazione con LEF Lighting o Newlab. I marchi appartengono ai rispettivi titolari. Usa il progetto solo con dispositivi che sei autorizzato a controllare.

## Compatibilità

Il protocollo è stato verificato su un dimmer LEF che si presenta via Bluetooth come `Newlab` ed espone il servizio GATT `00001523-1212-efde-1523-785feabcd123`. Accensione, spegnimento e luminosità sono stati provati sul dispositivo reale da Windows. L’integrazione è stata sviluppata per Home Assistant 2026.12.2. Altri modelli, configurazioni RGB e dimmer multicanale richiedono una verifica separata. Sono stati osservati timeout durante il rilevamento dei servizi GATT anche quando il dimmer era visibile. Il solo UUID del servizio non identifica un modello compatibile.

## Installazione tramite HACS

In HACS apri il menu ⋮ → **Repository personalizzati**. Aggiungi `https://github.com/epesfab/lef-lighting-home-assistant` come **Integrazione**. Seleziona la versione beta, scarica e riavvia Home Assistant. Segui i punti 3–5 sotto per configurare il dimmer.

## Installazione manuale

1. Verifica che l’integrazione **Bluetooth** di Home Assistant sia attiva e che il dimmer sia nel raggio di un adattatore o proxy che possa aprire connessioni.
2. Copia la cartella `custom_components/lef_lighting` nella directory di configurazione di Home Assistant. Il risultato deve essere `/config/custom_components/lef_lighting/manifest.json`.
3. Riavvia Home Assistant Core. Apri **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** e cerca **LEF Lighting BLE**.
4. Inserisci un nome, l’indirizzo Bluetooth del dimmer nel formato `AA:BB:CC:DD:EE:FF` e il PIN di quattro cifre configurato nell’app LEF Lighting. Usa l’indirizzo BLE mostrato da Home Assistant, non l’identificativo visualizzato dall’app iPhone.
5. Apri la nuova entità `light` per provare accensione, luminosità e spegnimento.

## Cambiare il PIN

Cambia il PIN nell’app LEF Lighting. Poi, in **Dispositivi e servizi**, apri il menu dell’integrazione **LEF Lighting BLE**, scegli **Riconfigura** e immetti il nuovo PIN. L’integrazione ricarica la stessa entità. Il campo è mascherato, accetta zeri iniziali e non ha un valore predefinito.

La configurazione controlla il formato del PIN senza inviare comandi. La lettura dello stato non verifica il PIN. Se la scrittura di autenticazione fallisce, il comando viene interrotto. Una risposta GATT positiva da sola non dimostra che il dimmer abbia accettato il PIN.

Home Assistant conserva il PIN nei dati dell’integrazione. Non includere PIN reali, backup, catture Bluetooth o file diagnostici nelle segnalazioni e nei contributi alla repository.

## Risoluzione dei problemi

- Se l’entità è **Non disponibile**, controlla che il dimmer sia alimentato e visibile in **Impostazioni → Dispositivi e servizi → Bluetooth**. Avvicina un adattatore o proxy se il segnale è intermittente.
- Se leggi lo stato ma i comandi non vengono confermati, chiudi l’app LEF sul telefono, controlla il PIN inserito e riprova.
- Se il dimmer è gestito da un’altra app o ha più canali, verifica prima che caratteristiche e comportamento corrispondano al modello descritto.

Documentazione di riferimento: [LEF Lighting App](https://www.lefgroup.com/lef-lighting-app/) e [Bluetooth in Home Assistant](https://www.home-assistant.io/integrations/bluetooth/).

## Diagnostica del dispositivo

Dalla versione 0.2.0 apri **Impostazioni → Dispositivi e servizi → LEF Lighting BLE → Dispositivi** e seleziona il dimmer. La sezione **Diagnostica** si aggiorna ogni 30 secondi usando gli annunci già ricevuti da Home Assistant e gli esiti delle operazioni della luce. Non apre connessioni aggiuntive.

- Leggi l'ultimo segnale in dBm insieme all'ora dell'ultimo annuncio e alla sorgente (indirizzo dell'adattatore o identificativo del proxy). Un valore più negativo indica un segnale più debole. Il dato può provenire dalla cache.
- Confronta l'ultimo annuncio con l'ultima comunicazione riuscita. Il dimmer può trasmettere annunci anche quando Home Assistant non riesce a leggerne lo stato.
- L'esito riguarda l'ultima lettura o comando. Gli errori consecutivi si azzerano al primo successo. Il totale dei timeout include anche le attese scadute prima della connessione.
- Contatori ed esiti ripartono a ogni riavvio o ricarica dell'integrazione. Il grafico del segnale usa la cronologia di Home Assistant se la registrazione è attiva.

### Recupero automatico dalla versione 0.3.0

Dopo un errore di lettura periodica viene eseguito un solo nuovo tentativo. La pausa cresce con gli errori consecutivi da 1 a 4 secondi. Nessun comando di scrittura viene ripetuto dall'integrazione. Dopo due timeout consecutivi, un errore di disconnessione o una segnalazione di connessione persa, viene tentata la pulizia delle connessioni e della cache Bluetooth del dimmer al massimo una volta ogni cinque minuti.

I contatori includono ogni tentativo. La durata in millisecondi comprende la connessione, lo scambio dati e la disconnessione, escludendo la coda, la pausa e il recupero successivo. Il limite è di 25 secondi per tentativo, più eventuale chiusura. La fase finale indica dove si è interrotto il tentativo. La ricerca servizi GATT viene distinta dalla connessione quando il driver BlueZ espone la relativa traccia.
