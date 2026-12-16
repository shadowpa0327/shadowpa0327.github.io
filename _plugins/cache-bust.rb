require 'digest/md5'

module Jekyll
  module CacheBust
    def bust_file_cache(file_name)
      local_file_name = file_name.slice(file_name.index('assets/')..-1)
      "#{file_name}?#{Digest::MD5.file(local_file_name).hexdigest}"
    end
  end
end

Liquid::Template.register_filter(Jekyll::CacheBust)
