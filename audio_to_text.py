from http import HTTPStatus
from dashscope.audio.asr import Transcription
import dashscope
import json
import argparse
import requests
import time
import uuid
from pathlib import Path


def load_config():
    """加载配置文件"""
    config_file = Path(__file__).parent / "config.json"

    if not config_file.exists():
        print(f"错误: 配置文件不存在，请创建 {config_file}")
        print(f"可以参考 config.example.json 创建配置文件")
        exit(1)

    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config
    except json.JSONDecodeError as e:
        print(f"错误: 配置文件格式错误 - {e}")
        exit(1)
    except Exception as e:
        print(f"错误: 加载配置文件失败 - {e}")
        exit(1)


# 加载配置
config = load_config()

# 从配置文件获取API信息
DASHSCOPE_API_KEY = config["dashscope"]["api_key"]
DOUBAO_APP_ID = config["doubao"]["app_id"]
DOUBAO_ACCESS_TOKEN = config["doubao"]["access_token"]
DOUBAO_RESOURCE_ID = config["doubao"]["resource_id"]
DOUBAO_SUBMIT_ENDPOINT = config["doubao"]["submit_endpoint"]
DOUBAO_QUERY_ENDPOINT = config["doubao"]["query_endpoint"]

dashscope.api_key = DASHSCOPE_API_KEY


def ensure_list(file_urls):
    """确保URL是列表格式"""
    return [file_urls] if isinstance(file_urls, str) else file_urls


def build_doubao_headers(request_id):
    """构建豆包API请求头"""
    return {
        "Content-Type": "application/json",
        "X-Api-App-Key": DOUBAO_APP_ID,
        "X-Api-Access-Key": DOUBAO_ACCESS_TOKEN,
        "X-Api-Resource-Id": DOUBAO_RESOURCE_ID,
        "X-Api-Request-Id": request_id,
        "X-Api-Sequence": "-1"
    }


def add_speaker_label(text_parts, speaker, segment_text, last_speaker):
    """添加说话人标签，自动合并同一说话人"""
    if speaker != last_speaker:
        label = f"\n发言人{speaker}： {segment_text}" if last_speaker is not None else f"发言人{speaker}： {segment_text}"
        text_parts.append(label)
    else:
        text_parts.append(segment_text)
    return speaker


def transcribe_audio(file_urls, language_hints=None, enable_speaker_info=False):
    """使用Paraformer模型将音频转换为文本"""
    file_urls = ensure_list(file_urls)

    params = {
        'model': 'paraformer-v2',
        'file_urls': file_urls,
        'language_hints': language_hints
    }

    # 只在用户指定时启用说话人检测
    if enable_speaker_info:
        params['speaker_detection_enabled'] = True

    task_response = Transcription.async_call(**params)

    print(f"任务已提交，任务ID: {task_response.output.task_id}")
    print("正在等待转录完成...")

    transcribe_response = Transcription.wait(task=task_response.output.task_id)

    if transcribe_response.status_code == HTTPStatus.OK:
        print('转录完成!')
        return transcribe_response.output
    else:
        print(f'转录失败: {transcribe_response.message}')
        return None


def transcribe_audio_doubao(file_urls, language_hints=None, enable_speaker_info=False):
    """使用豆包录音识别2.0模型将音频转换为文本"""
    file_urls = ensure_list(file_urls)
    request_id = str(uuid.uuid4())
    headers = build_doubao_headers(request_id)

    request_params = {"model_name": "bigmodel", "enable_itn": True}
    if enable_speaker_info:
        request_params["enable_speaker_info"] = True

    submit_data = {
        "user": {"uid": "doubao_user"},
        "audio": {"url": file_urls[0], "format": "mp3"},
        "request": request_params
    }

    try:
        # 提交任务
        response = requests.post(DOUBAO_SUBMIT_ENDPOINT, json=submit_data, headers=headers)
        response.raise_for_status()

        status_code = response.headers.get('X-Api-Status-Code', '')
        message = response.headers.get('X-Api-Message', '')

        print(f"豆包模型任务提交: {message}")

        if status_code != '20000000':
            print(f'豆包模型任务提交失败: {message} (状态码: {status_code})')
            return None

        print(f"任务ID: {request_id}")
        print("正在等待转录完成...")

        # 轮询查询结果
        for _ in range(60):
            time.sleep(2)

            query_response = requests.post(
                DOUBAO_QUERY_ENDPOINT,
                json={},
                headers=build_doubao_headers(request_id)
            )

            query_status_code = query_response.headers.get('X-Api-Status-Code', '')

            if query_status_code == '20000000':
                query_result = query_response.json()
                print('豆包模型转录完成!')
                return query_result
            elif query_status_code not in ['20000001', '20000002']:
                query_message = query_response.headers.get('X-Api-Message', '')
                print(f'豆包模型转录失败: {query_message} (状态码: {query_status_code})')
                return None

        print('豆包模型转录超时')
        return None

    except Exception as e:
        print(f'豆包模型调用异常: {str(e)}')
        return None


def print_result(model, urls, result):
    """打印转录结果为JSON格式"""
    output = []

    if model == 'doubao':
        if 'result' in result and isinstance(result['result'], dict):
            result_data = result['result']
            segments = []
            utterances = result_data.get('utterances', [])
            text_parts = []
            last_speaker = None

            for utterance in utterances:
                segment_text = utterance.get('text', '')
                segment = {
                    "text": segment_text,
                    "start": utterance.get('start_time', 0),
                    "end": utterance.get('end_time', 0)
                }

                additions = utterance.get('additions', {})
                if isinstance(additions, dict) and 'speaker' in additions:
                    speaker = additions['speaker']
                    segment["speaker"] = speaker
                    last_speaker = add_speaker_label(text_parts, speaker, segment_text, last_speaker)
                else:
                    text_parts.append(segment_text)
                    last_speaker = None

                segments.append(segment)

            output.append({
                "url": urls[0],
                "text": ' '.join(text_parts),
                "segments": segments
            })
    else:
        for idx, res in enumerate(result.results):
            url = res.get('file_url', urls[idx] if idx < len(urls) else 'Unknown')
            transcription_url = res.get('transcription_url')

            if not transcription_url:
                continue

            response = requests.get(transcription_url)
            if response.status_code != 200:
                continue

            data = response.json()
            if 'transcripts' not in data:
                continue

            for transcript in data['transcripts']:
                if 'sentences' not in transcript:
                    continue

                sentences = transcript['sentences']
                segments = []
                text_parts = []
                last_speaker = None

                for sentence in sentences:
                    segment_text = sentence.get('text', '')
                    segment = {
                        "text": segment_text,
                        "start": sentence.get('begin_time', 0),
                        "end": sentence.get('end_time', 0)
                    }

                    if 'speaker' in sentence:
                        speaker = sentence['speaker']
                        segment["speaker"] = speaker
                        last_speaker = add_speaker_label(text_parts, speaker, segment_text, last_speaker)
                    else:
                        text_parts.append(segment_text)
                        last_speaker = None

                    segments.append(segment)

                output.append({
                    "url": url,
                    "text": ' '.join(text_parts),
                    "segments": segments
                })
                break

    print(json.dumps(output, ensure_ascii=False, indent=2))


def main():
    """主函数，支持命令行参数"""
    parser = argparse.ArgumentParser(description='音频转文本工具，支持Paraformer和豆包模型')
    parser.add_argument('urls', nargs='+', help='音频URL（可传入多个）')
    parser.add_argument('--model', choices=['paraformer', 'doubao'], default='doubao',
                        help='选择使用的模型，默认为豆包录音识别2.0')
    parser.add_argument('--hints', nargs='*', default=['zh', 'en'], help='语言提示，默认为中文和英文')
    parser.add_argument('--speaker-info', action='store_true',
                        help='启用说话人识别（默认不启用）')

    args = parser.parse_args()

    # 根据模型选择进行转录
    transcribe_func = transcribe_audio_doubao if args.model == 'doubao' else transcribe_audio
    result = transcribe_func(args.urls, language_hints=args.hints, enable_speaker_info=args.speaker_info)

    # 打印结果
    if result:
        print_result(args.model, args.urls, result)


if __name__ == '__main__':
    main()
