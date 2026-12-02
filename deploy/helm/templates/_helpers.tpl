{{- define "envforge.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "envforge.fullname" -}}
{{- printf "%s-%s" .Release.Name (include "envforge.name" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "envforge.labels" -}}
app.kubernetes.io/name: {{ include "envforge.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end -}}

{{- define "envforge.selectorLabels" -}}
app.kubernetes.io/name: {{ include "envforge.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}
