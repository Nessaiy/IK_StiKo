Attribute VB_Name = "modStikoExport"
Option Compare Database
Option Explicit

' ===========================================================================
'  IK_StiKo - Projektdaten aus Access an das Programm übergeben
'
'  Einbau:
'   1. Dieses Modul in Access importieren (VBA-Editor: Datei > Datei importieren)
'   2. Unten STIKO_EXE auf den Pfad der IK_StiKo.exe anpassen
'   3. Im Projektformular einen Knopf "Stichprobenkontrolle" anlegen und beim
'      Klicken z. B. aufrufen (Feldnamen an Ihre Tabelle anpassen):
'
'        StikoStarten Me!ProjektNr, Me!Bauvorhaben, Me!Bauherr, Me!Firma
'
'  Ablauf: Es wird eine kleine Textdatei (JSON, UTF-8) im TEMP-Ordner
'  geschrieben und IK_StiKo damit gestartet. Das Programm übernimmt die
'  Felder automatisch.
'
'  Nur die Datei schreiben (ohne Programmstart): StikoExport(...)
' ===========================================================================

Private Const STIKO_EXE As String = "C:\Programme\IK_StiKo\IK_StiKo.exe"

Public Sub StikoStarten(ByVal ProjektNr As Variant, ByVal Bauvorhaben As Variant, _
                        Optional ByVal Bauherrschaft As Variant = Null, _
                        Optional ByVal Firma As Variant = Null, _
                        Optional ByVal KontrollNr As Variant = Null, _
                        Optional ByVal qTWP As Variant = Null)
    Dim datei As String
    datei = StikoExport(ProjektNr, Bauvorhaben, Bauherrschaft, Firma, KontrollNr, qTWP)

    If Dir(STIKO_EXE) = "" Then
        MsgBox "IK_StiKo wurde nicht gefunden:" & vbCrLf & STIKO_EXE & vbCrLf & vbCrLf & _
               "Die Exportdatei liegt hier und kann im Programm über " & _
               """Aus Access importieren"" geladen werden:" & vbCrLf & datei, vbExclamation, "IK_StiKo"
        Exit Sub
    End If
    Shell """" & STIKO_EXE & """ """ & datei & """", vbNormalFocus
End Sub

Public Function StikoExport(ByVal ProjektNr As Variant, ByVal Bauvorhaben As Variant, _
                            Optional ByVal Bauherrschaft As Variant = Null, _
                            Optional ByVal Firma As Variant = Null, _
                            Optional ByVal KontrollNr As Variant = Null, _
                            Optional ByVal qTWP As Variant = Null) As String
    Dim datei As String, j As String
    datei = Environ$("TEMP") & "\StiKo_" & Format$(Now, "yyyymmdd_hhnnss") & ".txt"

    j = "{" & vbCrLf
    j = j & JsonFeld("projekt_nr", ProjektNr) & "," & vbCrLf
    j = j & JsonFeld("bauvorhaben", Bauvorhaben) & "," & vbCrLf
    j = j & JsonFeld("bauherrschaft", Bauherrschaft) & "," & vbCrLf
    j = j & JsonFeld("firma", Firma) & "," & vbCrLf
    j = j & JsonFeld("kontroll_nr", KontrollNr) & "," & vbCrLf
    j = j & JsonFeld("qtwp", qTWP) & vbCrLf
    j = j & "}"

    SchreibeUtf8 datei, j
    StikoExport = datei
End Function

Private Function JsonFeld(ByVal schluessel As String, ByVal wert As Variant) As String
    JsonFeld = "  """ & schluessel & """: """ & JsonText(Nz(wert, "") & "") & """"
End Function

Private Function JsonText(ByVal s As String) As String
    s = Replace(s, "\", "\\")
    s = Replace(s, """", "\""")
    s = Replace(s, vbCrLf, "\n")
    s = Replace(s, vbCr, "\n")
    s = Replace(s, vbLf, "\n")
    s = Replace(s, vbTab, "\t")
    JsonText = s
End Function

Private Sub SchreibeUtf8(ByVal pfad As String, ByVal inhalt As String)
    Dim st As Object
    Set st = CreateObject("ADODB.Stream")
    st.Type = 2            ' Text
    st.Charset = "utf-8"
    st.Open
    st.WriteText inhalt
    st.SaveToFile pfad, 2  ' überschreiben
    st.Close
End Sub
