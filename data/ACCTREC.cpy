      * Sample account record (made up for this demo)
       01  ACCT-REC.
           05  ACCT-ID          PIC X(8).
           05  CUST-NAME        PIC X(20).
           05  BRANCH-CODE      PIC 9(4).
           05  BALANCE          PIC S9(9)V99 COMP-3.
           05  INT-RATE         PIC 9V9999.
           05  LAST-TXN-AMT     PIC S9(7)V99.
           05  MONTHLY-FEE      PIC S9(3)V99 COMP-3 OCCURS 3 TIMES.
