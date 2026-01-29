from ipykernel.kernelbase import Kernel
import os
import re

######################################################################################
def wl_response(wl_cell):
        jwlsin = open('/dev/shm/jwlsin', 'w')
        jwlsin.write(wl_cell)
        jwlsin.close()
        return os.popen('cat /dev/shm/jwlsin | nc 127.0.0.1 5858').read()


#####################################################################################
class JWLS_2_kernel(Kernel):
    
    implementation = 'JWLS_2'
    implementation_version = '2.0'
    language = 'Wolfram Language'
    language_info = {'name': 'WolframScript',
                     'codemirror_mode': 'mathematica',
                     'mimetype': 'text/x-mathematica',
                     'file_extension': '.wl'}
                     
    banner = "Jupyter for Wolfram Language Scripts"


    graphics_mode = 'inline'

    ##################################################################################
    def do_execute(self, code, silent, store_history=False, user_expressions=None,
                   allow_stdin=False):
        if re.match('^%[^ ]+', code):
            raise NotImplementedError
        if self.graphics_mode == 'inline':
            result = wl_response(code +
                                 '//Switch[#,_Graphics,'
                                     'Export[CreateFile[],#,"SVG"]//SVGExport//InputForm,'
                                     '_,#/.x_Graphics:>PythonPlot[x]]&')
            if m := re.match('^SVGExport\\["([^"]+)"\\]', result):
                svg_file = m.group(1) 
                with open(svg_file) as f:
                    self.send_response(self.iopub_socket, 'display_data', {'data': {'image/svg+xml': f.read()}})
                os.remove(svg_file)
            else:
                self.send_stream_content(result)
        elif self.graphics_mode == 'extern':
            self.send_stream_content(wl_response('('+code + ')/.x_Graphics:>PythonPlot[x]'))
        else:
            self.send_stream_content(wl_response(code))

        return {'status': 'ok', 'execution_count': self.execution_count, 'payload': [], 'user_expressions': {} }
               
    
    def send_stream_content(self, stream_content):
        return self.send_response(self.iopub_socket, 'stream', {'name': 'stdout', 'text': stream_content})


    ##################################################################################
    def do_complete(self, code, cursor_pos):
        code = code[:cursor_pos]
        default = {'matches': [], 'cursor_start': 0,
                   'cursor_end': cursor_pos,
                   'status': 'ok'}
       
        if not code or code[-1] == ' ':
            return default
        
        token =  code.replace(';', ' ').replace('@', ' ').replace('/', ' '
                    ).replace('?', ' ').replace(',', ' ').replace('.', ' '
                    ).replace('>', ' ').replace('<', ' ').replace(':', ' '
                    ).replace('[', ' ').replace(']', ' ').replace('(', ' '
                    ).replace(')', ' ').replace('{', ' ').replace('}', ' '
                    ).replace('_', ' ').replace('-', ' ').replace('+', ' '
                    ).replace('*', ' ').replace('#', ' ').replace('=', ' '
                    ).replace('"', ' ').replace('~', ' ').replace('&', ' '
                    ).replace('|', ' ').replace('!', ' ').split()[-1]
                            
        start = cursor_pos - len(token)
        
        matches = wl_response('StringRiffle@Names@"{}*"'.format(token)).split()

        return {'matches': matches, 'cursor_start': start,
                'cursor_end': cursor_pos,
                'status': 'ok'}
