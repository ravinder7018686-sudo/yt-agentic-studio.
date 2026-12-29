import os, sys, json, argparse
from pathlib import Path
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES=["https://www.googleapis.com/auth/youtube.upload"]
def credentials():
    cid=os.getenv("YOUTUBE_CLIENT_ID"); secret=os.getenv("YOUTUBE_CLIENT_SECRET")
    refresh=os.getenv("YOUTUBE_REFRESH_TOKEN")
    if not all([cid,secret,refresh]): raise RuntimeError("Set YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET and YOUTUBE_REFRESH_TOKEN.")
    return Credentials(None,refresh_token=refresh,token_uri="https://oauth2.googleapis.com/token",
        client_id=cid,client_secret=secret,scopes=SCOPES)

def auth():
    cid=input("OAuth Client ID: ").strip(); sec=input("OAuth Client Secret: ").strip()
    config={"installed":{"client_id":cid,"client_secret":sec,"auth_uri":"https://accounts.google.com/o/oauth2/auth",
      "token_uri":"https://oauth2.googleapis.com/token","redirect_uris":["http://localhost"]}}
    Path("oauth_client.json").write_text(json.dumps(config))
    flow=InstalledAppFlow.from_client_config(config,SCOPES)
    creds=flow.run_local_server(port=0,access_type="offline",prompt="consent")
    print("\nSAVE THIS AS YOUTUBE_REFRESH_TOKEN SECRET:\n"+creds.refresh_token)
    Path("oauth_client.json").unlink(missing_ok=True)

def upload(video,metadata,privacy):
    creds=credentials()
    if creds.expired and creds.refresh_token: creds.refresh(Request())
    yt=build("youtube","v3",credentials=creds)
    meta=json.loads(Path(metadata).read_text(encoding="utf-8"))
    body={"snippet":{"title":meta["title"],"description":meta["description"],
                     "tags":meta.get("tags",[]),"categoryId":meta.get("categoryId","27")},
          "status":{"privacyStatus":privacy,"selfDeclaredMadeForKids":False}}
    req=yt.videos().insert(part="snippet,status",body=body,
      media_body=MediaFileUpload(str(video),chunksize=-1,resumable=True))
    response=None
    while response is None:
        status,response=req.next_chunk()
        if status: print(f"Upload {int(status.progress()*100)}%")
    print("Uploaded video ID:",response["id"])
    print("URL: https://www.youtube.com/watch?v="+response["id"])

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--auth",action="store_true")
    p.add_argument("--video"); p.add_argument("--metadata"); p.add_argument("--privacy",choices=["private","unlisted","public"],default="private")
    a=p.parse_args()
    if a.auth: auth()
    elif a.video and a.metadata: upload(a.video,a.metadata,a.privacy)
    else: p.error("Use --auth or provide --video and --metadata.")
