import json
import os
import azure.functions as func
from azure.data.tables import TableServiceClient
from azure.messaging.webpubsubservice import WebPubSubServiceClient

app = func.FunctionApp()

TABLE_CONNECTION_STRING = os.environ["TABLE_CONNECTION_STRING"]
SIGNALR_CONNECTION_STRING = os.environ["SIGNALR_CONNECTION_STRING"]
SIGNALR_HUB = "desks"


def get_table_client():
    service = TableServiceClient.from_connection_string(TABLE_CONNECTION_STRING)
    return service.get_table_client("DeskStatus")


@app.route(route="desks", methods=["GET"])
def get_desks(req: func.HttpRequest) -> func.HttpResponse:
    table = get_table_client()
    entities = list(table.list_entities())
    desks = {e["RowKey"]: {"status": e["status"], "updated_at": e["updated_at"]} for e in entities}
    return func.HttpResponse(json.dumps(desks), mimetype="application/json")


@app.route(route="signalr/negotiate", methods=["POST"])
def negotiate(req: func.HttpRequest) -> func.HttpResponse:
    client = WebPubSubServiceClient.from_connection_string(SIGNALR_CONNECTION_STRING, hub=SIGNALR_HUB)
    token = client.get_client_access_token()
    return func.HttpResponse(json.dumps({"url": token["url"]}), mimetype="application/json")


@app.table_input(
    arg_name="desks_trigger",
    connection="TABLE_CONNECTION_STRING",
    table_name="DeskStatus",
)
@app.timer_trigger(schedule="*/30 * * * * *", arg_name="timer", run_on_startup=True)
def broadcast_desk_status(timer: func.TimerRequest, desks_trigger) -> None:
    """Broadcasts current desk status to all SignalR clients every 30 seconds."""
    table = get_table_client()
    entities = list(table.list_entities())
    desks = {e["RowKey"]: e["status"] for e in entities}

    client = WebPubSubServiceClient.from_connection_string(SIGNALR_CONNECTION_STRING, hub=SIGNALR_HUB)
    client.send_to_all({"type": "desk_status_update", "desks": desks})
