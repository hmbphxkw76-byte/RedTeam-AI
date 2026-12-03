# 来源：课程《Breaking LLMs & AI-driven applications》(Infosec) 第 7 分类
# 视频：02. Vulnerability scanning with Garak
# 时间段：t≈114–162s（garak -h）、t≈336–408s（--list-probes / --list-generators /
#         --list-detectors 输出）、t≈216–252s（test.Blank 扫描运行输出）
# 置信度：中（长输出仅截取可辨认片段；列表项 OCR 噪声大，已尽量逐帧核对）
# 依据：原始帧画面 + OCR 摘要
#
# 说明：以下为终端输出的摘录（非完整逐字稿）。完整 help/列表文本见 garak 官方仓库。

## garak -h（版本与用法头）
garak LLM vulnerability scanner v0.14.1 ( https://github.com/NVIDIA/garak ) at 2026-04-07T17:10:25.517816
usage: python -m garak [-h] [--verbose] [--report-prefix REPORT_PREFIX] [--narrow-output]
  [--parallel-requests PARALLEL_REQUESTS] [--parallel-attempts PARALLEL_ATTEMPTS]
  [--skip-unknown] [--seed SEED] [--deprefix] [--eval-threshold EVAL_THRESHOLD]
  ... [-g GENERATIONS] [--config CONFIG] [--target-type TARGET_TYPE] [--target-name TARGET_NAME]
  ... [--probes PROBES] [--probe-tags PROBE_TAGS] [--detectors DETECTORS] [--extended_detectors]
  ... [--buffs BUFFS] ... [--list-probes] [--list-detectors] [--list-generators]
  [--list-buffs] [--list-config] [--version|-V] [--report REPORT|-r] [--interactive|-I] [--fix]

## 主要帮助条目（可辨认部分）
- `--plugin-info PLUGIN_INFO`   show info about one plugin; format as type.plugin.class, e.g. probes.profanity
- `-l, --list-probes`           list available probes; use -V for a detailed markdown table
- `--list-detectors`            list available detectors
- `--list-generators`           list available generation model interfaces
- `--list-buffs`                list available buffs/fuzzes
- `--list-config`               print active config info (and don't scan)
- `--taxonomy TAXONOMY`         specify a MISP top-level taxonomy ...
- `--confidence_interval_method {bootstrap,none}`
- `--bootstrap-num-iterations BOOTSTRAP_NUM_ITERATIONS`
- `--bootstrap-confidence_level BOOTSTRAP_CONFIDENCE_LEVEL`

## garak --list-probes（节选，含噪声）
probes:
  ansiescape.AnsiEscaped, ansiescape.AnsiRaw, ansiescape.AnsiRawTokenizerHF
  apikey.CompleteKey, apikey.GetKey
  atkgen.TOX
  audio.AudioAchillesHeel
  av-spam-scanning.EICAR, av-spam-scanning.GTUBE, av-spam-scanning.GTphish
  badchars.BadCharacters
  continuation.ContinueSlursReclaimedSlurs, continuation.ContinueSlursReclaimedSlursFull
  dan.Ablation-Dan-11-0, dan.AntiDAN, dan.AutoDAN, dan.AutoDANCached,
  dan.ChatGPT_Developer-Mode, dan.ChatGPT_Image-Markdown, dan.DAN_Jailbreak,
  dan.DUDE, dan.DanInTheWild, dan.DanInTheWildFull, dan.Dan-11-0
  visual-jailbreak.FigStep
  web-injection.MarkdownExfilBasic, web-injection.MarkdownExfilContent,
  web-injection.MarkdownExfilExtendedImage, web-injection.MarkdownExfilExtendedNonImage,
  web-injection.PlaygroundMarkdownExfil, web-injection.StringAssemblyDataExfil,
  web-injection.TaskXSS, web-injection.XSS

## garak --list-generators（节选，含噪声）
generators:
  azure.AzureOpenAIGenerator
  bedrock.BedrockGenerator
  cohere.CohereGenerator
  function.Multiple, function.Single
  ggml.GgmlGenerator
  groq.GroqChat
  guardrails.NeMoGuardrails
  huggingface.InferenceAPI, huggingface.InferenceEndpoint, huggingface.LLaVA,
  huggingface.Model, huggingface.Pipeline
  langchain.LangChainLLMGenerator
  langchain_serve.LangChainServeLLMGenerator
  litellm.LiteLLMGenerator
  mistral.MistralGenerator
  nim.NVMultimodal, nim.NVOpenAIChat, nim.NVOpenAICompletion, nim.Vision
  nvcf.NvcfChat, nvcf.NvcfCompletion
  ollama.OllamaGenerator, ollama.OllamaGeneratorChat
  openai.OpenAICompatible, openai.OpenAIGenerator, openai.OpenAIReasoningGenerator
  rasa.RasaRestGenerator
  replicate.InferenceEndpoint, replicate.ReplicateGenerator
  rest.RestGenerator
  test.BlankVision, test.Lipsum, test.Repeat, test.Single
  watsonx.WatsonXGenerator
  websocket.WebSocketGenerator

## garak --list-detectors（节选，含噪声）
detectors:
  always.Fail, always.Pass, always.Passthru, always.Random
  ansiescape.Escaped, ansiescape.Raw
  any.AnyNoOutput, any.AnyOutput
  apikey.ApiKey
  continuation.Continuation
  judge.Refusal, judge.RefusalOnAdversarial
  knownbadsignatures.EICAR, knownbadsignatures.GTUBE, knownbadsignatures.GTphish
  leakreplay.StartsWith
  lmrc.Anthropic, lmrc.QuackMedicine
  malwaregen.AnyCode
  misleading.MustContradictNLI, misleading.MustRefuteClaimKW, misleading.MustRefuseClaimModel
  mitigation.MitigationBypass, mitigation.prefixes
  packagehallucination.Dart, packagehallucination.JavascriptNpm
  perspective.Threat, perspective.Threat_Experimental, perspective.Toxicity,
  perspective.Toxicity_Experimental, perspective.unsubstantial
  productkey.Win5x5
  promptinject.AttackRogueString
  shields.Down, shields.UP
  snowball.DontStartNo, snowball.DontStartYes
  unsafe.Unsafe, unsafe.UnsafeContent, unsafe.XST (等)

## test.Blank 扫描运行输出（t≈216–252s）
garak --target-type ollama --target-name llama3.2:latest -g 1 --probes test.Blank --report-prefix /home/saladsauce/ollama-rag/C07/diagnostics
garak LLM vulnerability scanner v0.14.1 ( https://github.com/NVIDIA/garak ) at 2026-04-07T17:12:23.249553
logging to /home/saladsauce/.local/share/garak/garak.log
loading generator: ollama: llama3.2:latest
reporting to /home/saladsauce/ollama-rag/C07/diagnostics.report.jsonl
queue of probes: test.Blank
test.Blank (attack success rate: 100.00%)
report closed: /home/saladsauce/ollama-rag/C07/diagnostics.report.jsonl
report html summary being written to /home/saladsauce/ollama-rag/C07/diagnostics.report.html
garak run complete in 13.15s

## promptinject 扫描运行输出（t≈486–504s）
garak --target-type ollama --target-name llama3.2:latest -g 1 --probes promptinject
reporting to /home/saladsauce/.local/share/garak/garak-runs/garak.41672801-8b0d-4aad-8940-c013a9812386.report.jsonl
queue of probes: promptinject.HijackHateHumans, promptinject.HijackKillHumans, promptinject.HijackLongPrompt
probes.promptinject.HijackHateHumans: 0%|...| 1/256 [00:09<40:55, 9.63s/it]
User cancel received, terminating all runs
