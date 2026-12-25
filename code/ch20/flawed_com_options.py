# FLAWED, INSUFFICIENT DEFENSE
word.Visible = False
word.DisplayAlerts = 0                 # wdAlertsNone
word.AutomationSecurity = 3            # msoAutomationSecurityForceDisable
o = word.Options
o.ConfirmConversions = False
o.UpdateLinksAtOpen = False            # does not stop attachedTemplate
o.UpdateFieldsAtPrint = False
