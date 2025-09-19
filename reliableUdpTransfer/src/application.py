# FINAL EXAM APPLICATION
import argparse
import ipaddress
from datetime import datetime
import struct
import client as c
import server as s

# Hardcoded header format and size, because they are constant for this app
HEADER_FORMAT = 'HHHH'  # 8 byte header, sectioned [2|2|2|2]
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)  # 8 bytes, but chose variable out of preference for modifiability

# Flags - misunderstood
DAT_FLAG = 1 << 4  # Flag to indicate data transfer
SYN_FLAG = 1 << 3
ACK_FLAG = 1 << 2
FIN_FLAG = 1 << 1
RST_FLAG = 1 << 0  # I´m not going to use the R flag in this assignment, so the value is set to 0
#I removed most custom flags functionality when I misinterpreted:
"flags (only 4 bits are used for connection establishment, teardown, and acknowledgment packets"
# as us not being allowed to use custom flags (more than 4 bits)

# Timestamps for print
timestamp = datetime.now().strftime('%H:%M:%S.%f')


def create_packet(seq_nmb, ack_nmb, flags, win_size, data):
    """Def:
    Description:
    Takes in sequence number, acknowledgment number, flags, window size to make the header. As well as the data
    to pack with the header. Returns a packet containing header and data
    Arguments:
        seq_nmb (int): sequence number
        ack_nmb (int): acknowledgment number
        flags (int): bit flag representing packet content/type
        win_size (int): size of sending window
        data (bytes): payload
    Returns:
        packet (bytes): containing all input
    """
    header = struct.pack(HEADER_FORMAT, seq_nmb, ack_nmb, flags, win_size)  # creates a header using input
    packet = header + data  # Packing header with data
    return packet


def unpack_packet(packet):  #
    """Def:
     Description:
     Parses a packet, and then the header to return header fields content and message/data
     Arguments:
         packet (bytes): contains header and data (payload)
     Returns:
         seq_nmb (int): sequence number of the packet
         ack_nmb (int): acknowledgment number
         flags (int): bit flag representing packet content/type
         win_size (int): size of sending window
         data (bytes): payload
     """
    # Header contents
    header = packet[:HEADER_SIZE]  # extracts header from packet
    seq_nmb, ack_nmb, flags, win_size = struct.unpack(HEADER_FORMAT, header)  # extracts fields from header
    # Data
    data = packet[HEADER_SIZE:]  # Extracts data

    return seq_nmb, ack_nmb, flags, win_size, data  # returns parsed packet conten


def parsing_flags(flags):  # Copied from https://github.com/safiqul/2410/blob/main/header/header.py
    """Def:
    Description:
    Takes in flags, parses them using bitwise AND to check if the corresponding bit is set to 1 for each protocol flag.
    Each bit represents a different protocol flag: Data, Synchronization, Acknowledgement and Finish. Reset is not
    incorporated. Returns each protocol flags as an int (0 (false) or >0 (true))
    Arguments:
        flags (int): bit flag representing packet content/type
    Returns:
        dat (int): True if 5th bit is set to 1, otherwise False
        syn (int): True if 4th bit is set to 1, otherwise False
        ack (int): True if 3rd bit is set to 1, otherwise False
        fin (int): True if 2nd bit is set to 1, otherwise False
    """
    dat = flags & (1 << 4)  # if 'flags' is set to 16 (2^4), fifth bit is set, which sets 'dat' to 16
    syn = flags & (1 << 3)
    ack = flags & (1 << 2)
    fin = flags & (1 << 1)
    return dat, syn, ack, fin


def main():
    """Def: Parses command line arguments and starts either server or client mode.
    - Server mode:
        * Takes IP, Port and optionally a sequence number to discard. Uses 10.0.1.2 and 8088 as default IP and Port
        * Runs server using input
    - Client mode:
        * Requires file path, and takes IP, Port and optionally a senders window. Uses same default IP/Port as Server
        mode and default sending window 3
        * Runs client mode using input
    - Validates IP and port before running modes
    """
    parser = argparse.ArgumentParser(description='DRTP application')

    # Selecting mode
    parser.add_argument('-s', '--server', help='Server mode', action='store_true')
    parser.add_argument('-c', '--client', help='Client mode', action='store_true')

    # Common input
    parser.add_argument('-i', '--ip', type=str, help='Servers IP address', default='10.0.1.2')
    parser.add_argument('-p', '--port', type=int, help='Servers Port number', default=8088)

    # SERVER input only - drop packet (optional):
    parser.add_argument('-d', '--discard', type=int, help="Sequence number to be disccarded", default=0,
                        required=False)

    # Client input only - file and senders window
    parser.add_argument("-f", '--file', type=str, help="File path", required=False)
    parser.add_argument('-w', '--win_size', type=int, help="Window size", default=3, required=False)

    # parse arguments
    args = parser.parse_args()

    # Check IP, try again if wrong
    while True:
        try:
            ipaddress.ip_address(args.ip)
            break
        except ValueError:
            args.ip = input("Please enter a valid IP address: (notation: x.x.x.x)")

    # Check port, try again -- or default??
    while not (65536 > args.port > 1024):
        try:
            args.port = int(input("Please enter a valid port: range = [1024, 65535]"))
        except ValueError:
            print("Please enter a valid port")

    # initiate selected mode
    if args.server:
        s.server(args.ip, args.port, args.discard)
    elif args.client:
        c.client(args.file, args.ip, args.port, args.win_size)
    else:
        parser.error('server or client mode is required')


if __name__ == '__main__':
    main()
