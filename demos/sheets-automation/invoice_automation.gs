/**
 * Automated Invoice & Expense Tracker — Google Apps Script
 * Author: Kartik Basrani (kbasrani111@gmail.com)
 *
 * Setup:
 * 1. Open your Google Sheet -> Extensions -> Apps Script
 * 2. Paste this file into Code.gs and save
 * 3. Reload the sheet to see the custom "Automation Tools" menu
 */

const SHEET_INVOICES = 'Invoices';
const SHEET_TEMPLATE = 'Invoice_Template';
const SHEET_AUDIT = 'Automation_Log';
const TAX_RATE = 0.18; // 18% GST/VAT — adjust per client region
const DRIVE_FOLDER_NAME = 'Generated Invoices PDF';

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('Automation Tools')
    .addItem('Recalculate Totals', 'recalculateAllRows')
    .addItem('Generate Selected PDF Invoice', 'generateSelectedInvoicePdf')
    .addItem('Batch Send Pending Invoices', 'batchProcessPending')
    .addToUi();
}

/**
 * Validates numeric inputs and calculates subtotal, tax, and grand total.
 */
function recalculateAllRows() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName(SHEET_INVOICES);
  if (!sheet) throw new Error(`Missing tab: ${SHEET_INVOICES}`);

  const lastRow = sheet.getLastRow();
  if (lastRow < 2) return;

  // Columns: A=ID, B=Client, C=Email, D=Description, E=Qty, F=Rate, G=Subtotal, H=Tax, I=Total, J=Status, K=UpdatedAt
  const range = sheet.getRange(2, 1, lastRow - 1, 11);
  const values = range.getValues();
  const now = new Date();

  values.forEach((row) => {
    const qty = Number(row[4]) || 0;
    const rate = Number(row[5]) || 0;
    if (qty > 0 && rate > 0) {
      const subtotal = roundCurrency(qty * rate);
      const tax = roundCurrency(subtotal * TAX_RATE);
      row[6] = subtotal;
      row[7] = tax;
      row[8] = roundCurrency(subtotal + tax);
      if (!row[9]) row[9] = 'Pending';
      row[10] = now;
    } else if (row[0]) {
      row[9] = 'Check Inputs';
    }
  });

  range.setValues(values);
  appendLog('RECALCULATE', `Updated ${values.length} invoice rows.`);
  SpreadsheetApp.getActive().toast('Invoice totals recalculated.', 'Automation Tools', 4);
}

/**
 * Populates Invoice_Template with the active row, exports PDF to Drive,
 * marks status as "Generated", and logs the Drive file URL.
 */
function generateSelectedInvoicePdf() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName(SHEET_INVOICES);
  const rowIdx = sheet.getActiveRange().getRow();
  if (rowIdx < 2) {
    SpreadsheetApp.getUi().alert('Select an invoice row (row 2 or below) first.');
    return;
  }

  recalculateAllRows();
  const row = sheet.getRange(rowIdx, 1, 1, 11).getValues()[0];
  const pdfUrl = exportRowToPdf(ss, row);

  sheet.getRange(rowIdx, 10).setValue('PDF Ready');
  sheet.getRange(rowIdx, 11).setValue(new Date());
  appendLog('PDF_EXPORT', `Invoice ${row[0]} exported -> ${pdfUrl}`);
  SpreadsheetApp.getUi().alert(`Invoice ${row[0]} saved to Google Drive:\n${pdfUrl}`);
}

function batchProcessPending() {
  recalculateAllRows();
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName(SHEET_INVOICES);
  const values = sheet.getRange(2, 1, Math.max(sheet.getLastRow() - 1, 0), 11).getValues();
  let count = 0;

  values.forEach((row, idx) => {
    if (String(row[9]).trim() === 'Pending' && row[2]) {
      const pdfUrl = exportRowToPdf(ss, row);
      sheet.getRange(idx + 2, 10).setValue('Sent');
      sheet.getRange(idx + 2, 11).setValue(new Date());
      appendLog('BATCH_SEND', `Marked ${row[0]} as Sent (${pdfUrl})`);
      count += 1;
    }
  });

  SpreadsheetApp.getActive().toast(`Processed ${count} pending invoices.`, 'Automation Tools', 5);
}

function exportRowToPdf(ss, row) {
  const template = ss.getSheetByName(SHEET_TEMPLATE);
  if (!template) throw new Error(`Missing tab: ${SHEET_TEMPLATE}`);

  template.getRange('B2').setValue(row[0]); // Invoice ID
  template.getRange('B3').setValue(row[1]); // Client Name
  template.getRange('B4').setValue(row[2]); // Client Email
  template.getRange('A7').setValue(row[3]); // Line Description
  template.getRange('B7').setValue(row[4]); // Qty
  template.getRange('C7').setValue(row[5]); // Unit Rate
  template.getRange('D7').setValue(row[6]); // Subtotal
  template.getRange('D8').setValue(row[7]); // Tax
  template.getRange('D9').setValue(row[8]); // Total
  SpreadsheetApp.flush();

  const url = `${ss.getUrl().replace(/edit$/, '')}export?format=pdf&gid=${template.getSheetId()}&portrait=true&fitw=true`;
  const blob = UrlFetchApp.fetch(url, {
    headers: { Authorization: `Bearer ${ScriptApp.getOAuthToken()}` },
  }).getBlob().setName(`Invoice_${row[0]}.pdf`);

  const folder = getOrCreateFolder(DRIVE_FOLDER_NAME);
  const file = folder.createFile(blob);
  return file.getUrl();
}

function getOrCreateFolder(name) {
  const folders = DriveApp.getFoldersByName(name);
  return folders.hasNext() ? folders.next() : DriveApp.createFolder(name);
}

function appendLog(action, message) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let log = ss.getSheetByName(SHEET_AUDIT);
  if (!log) {
    log = ss.insertSheet(SHEET_AUDIT);
    log.appendRow(['Timestamp', 'Action', 'Details']);
  }
  log.appendRow([new Date(), action, message]);
}

function roundCurrency(num) {
  return Math.round((Number(num) + Number.EPSILON) * 100) / 100;
}
